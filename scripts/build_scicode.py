#!/usr/bin/env python3
"""Build SciCode (scicode-bench/SciCode, Apache-2.0) as offline agent tasks.

Each SciCode main problem becomes one task: the executor writes every step's function into
/app/solution.py, and the task counts as solved only if every step passes its numeric tests.

Inputs (not in git; see docs/lab-notes.md):
  .cache/datasets/scicode-data/problems_{dev,test}.jsonl   (HF SciCode1/SciCode)
  .cache/datasets/scicode-data/SciCode_test/test_data.h5   (official Google Drive, sha256 48b0272a…)
  .cache/datasets/scicode-src/repo                         (the repo, for scicode/compare/cmp.py)

Outputs:
  image llm-second-opinion/scicode:1   (Python + numpy/scipy/sympy; no tests, no targets)
  runs/tasks/scicode/<id>/tests/       (copied to /tests only at grading: runner, targets, cmp)
  runs/tasks/scicode/manifest.yaml

Variants: `--background` adds SciCode's scientist-written step background to the statement
(task ids end in `-bg`), the "decisive facts handed over" ceiling.

Validation, offline (`--network none`): the dev split's ground-truth code must pass and an empty
solution must fail. The test split has no public ground truth: only the empty check runs.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / ".cache/datasets/scicode-data"
SRC = REPO / ".cache/datasets/scicode-src/repo"
H5 = DATA / "SciCode_test/test_data.h5"
WORK = REPO / "runs/tasks/scicode"
IMAGE = "llm-second-opinion/scicode:1"

# numpy 1.26 / scipy 1.13: SciCode's era (two problems import scipy.integrate.simps, removed in 1.14).
DOCKERFILE = """\
FROM python:3.11-slim
RUN pip install --no-cache-dir numpy==1.26.4 scipy==1.13.1 sympy==1.12 matplotlib==3.8.4 h5py==3.12.1
WORKDIR /app
RUN touch /app/solution.py
"""

EVAL_CMD = "mkdir -p /logs/verifier && python3 /tests/run_tests.py"

RUN_TESTS = r'''#!/usr/bin/env python3
"""Grade /app/solution.py: each step's tests run in a fresh interpreter (as SciCode does)."""
import json, pickle, subprocess, sys, tempfile, os
spec = json.load(open("/tests/spec.json"))
ok_all = True
for step in spec["steps"]:
    code = [spec["deps"], open("/app/solution.py").read(), "",
            "import pickle, sys", "sys.path.insert(0, '/tests')",
            f"targets = pickle.load(open('/tests/targets.pkl', 'rb'))[{step['id']!r}]"]
    for i, t in enumerate(step["tests"]):
        code += [f"target = targets[{i}]", t]
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write("\n".join(code) + "\n")
    try:
        r = subprocess.run([sys.executable, f.name], capture_output=True, text=True,
                           timeout=spec["step_timeout_s"], cwd="/app")
        ok, tail = r.returncode == 0, (r.stderr or r.stdout)[-800:]
    except subprocess.TimeoutExpired:
        ok, tail = False, "timeout"
    os.unlink(f.name)
    print(f"step {step['id']}: {'PASS' if ok else 'FAIL'}")
    if not ok:
        print(tail)
    ok_all &= ok
open("/logs/verifier/reward.txt", "w").write("1\n" if ok_all else "0\n")
sys.exit(0 if ok_all else 1)
'''

EXTRACT = r'''
import json, pickle, sys, types
sys.path.insert(0, "/src")
sys.modules["datasets"] = types.SimpleNamespace(load_dataset=None)  # parse.py imports it; unused here
from scicode.parse.parse import process_hdf5_to_tuple
want = json.load(open("/out/want.json"))
for pid, steps in want.items():
    t = {sid: process_hdf5_to_tuple(sid, n, "/data/test_data.h5") for sid, n in steps.items()}
    pickle.dump(t, open(f"/out/{pid}.pkl", "wb"))
'''


def sh(*args: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(list(args), capture_output=True, text=True, **kw)


def statement(p: dict, background: bool) -> str:
    out = [
        "Implement a scientific computing task in Python, step by step. Write every function "
        "below, with exactly the given name and signature, into `/app/solution.py`.",
        "",
        "Only these imports are available, and the grader puts them at the top of your file "
        "(you may repeat them):",
        "```python",
        p["required_dependencies"].strip(),
        "```",
        "Later steps may call functions from earlier steps. Your code is graded on hidden "
        "numeric tests for every step; the task counts as solved only if all steps pass. "
        "No tests are provided: check your functions yourself.",
        "",
        "## Main problem",
        p["problem_description_main"].strip(),
        "",
        p["problem_io"].strip(),
    ]
    if background and p.get("problem_background_main", "").strip():
        out += ["", "Background:", p["problem_background_main"].strip()]
    for s in p["sub_steps"]:
        out += ["", f"## Step {s['step_number']}", s["step_description_prompt"].strip()]
        if background and s.get("step_background", "").strip():
            out += ["", "Background:", s["step_background"].strip()]
        out += ["", "```python", s["function_header"].rstrip(), "", s["return_line"].rstrip(), "```"]
    return "\n".join(out) + "\n"


def load(split: str) -> list[dict]:
    return [json.loads(line) for line in open(DATA / f"problems_{split}.jsonl")]


def build_image() -> None:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "Dockerfile").write_text(DOCKERFILE)
        r = sh("docker", "build", "-q", "-t", IMAGE, d)
        if r.returncode:
            sys.exit(f"image build failed:\n{r.stderr[-2000:]}")


def extract_targets(problems: list[dict], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    want = {
        str(p["problem_id"]): {s["step_number"]: len(s["test_cases"]) for s in p["sub_steps"]}
        for p in problems
    }
    (out / "want.json").write_text(json.dumps(want))
    (out / "extract.py").write_text(EXTRACT)
    r = sh(
        "docker", "run", "--rm", "--network", "none",
        "-v", f"{H5.parent}:/data:ro", "-v", f"{SRC / 'src'}:/src:ro", "-v", f"{out}:/out",
        IMAGE, "python3", "/out/extract.py",
    )
    if r.returncode:
        sys.exit(f"target extraction failed:\n{r.stderr[-2000:]}")


def task_tests(p: dict, pkl: Path, dest: Path, step_timeout_s: int) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "scicode/compare").mkdir(parents=True)
    (dest / "scicode/__init__.py").write_text("")
    (dest / "scicode/compare/__init__.py").write_text("")
    shutil.copy(SRC / "src/scicode/compare/cmp.py", dest / "scicode/compare/cmp.py")
    shutil.copy(pkl, dest / "targets.pkl")
    (dest / "run_tests.py").write_text(RUN_TESTS)
    spec = {
        "deps": p["required_dependencies"],
        "step_timeout_s": step_timeout_s,
        "steps": [{"id": s["step_number"], "tests": s["test_cases"]} for s in p["sub_steps"]],
    }
    (dest / "spec.json").write_text(json.dumps(spec, indent=1))


def grade_offline(tests: Path, solution: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "solution.py").write_text(solution)
        r = sh(
            "docker", "run", "--rm", "--network", "none",
            "-v", f"{tests}:/tests:ro", "-v", f"{d}:/app", IMAGE,
            "sh", "-c", EVAL_CMD,
        )
    return r.returncode == 0, r.stdout[-1500:] + r.stderr[-500:]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--only", nargs="*", help="problem ids")
    ap.add_argument("--step-timeout", type=int, default=300)
    args = ap.parse_args()

    problems = [p for p in load(args.split) if not args.only or str(p["problem_id"]) in args.only]
    build_image()
    image_id = sh("docker", "image", "inspect", IMAGE, "--format", "{{.Id}}").stdout.strip()
    targets = WORK / "targets"
    extract_targets(problems, targets)

    tasks, dropped = [], []
    for p in problems:
        pid = str(p["problem_id"])
        tests = WORK / pid / "tests"
        task_tests(p, targets / f"{pid}.pkl", tests, args.step_timeout)
        empty_ok, _ = grade_offline(tests, "")
        if empty_ok:
            dropped.append({"id": f"scicode-{pid}", "reason": "empty solution passes"})
            continue
        if args.split == "dev":
            gt = "\n\n".join(s["ground_truth_code"] for s in p["sub_steps"])
            gt_ok, log = grade_offline(tests, gt)
            if not gt_ok:
                dropped.append({"id": f"scicode-{pid}", "reason": "ground truth fails",
                                "detail": log[-600:]})
                print(f"{pid}: DROP ground truth fails\n{log[-600:]}")
                continue
        for bg in (False, True):
            tasks.append({
                "id": f"scicode-{pid}" + ("-bg" if bg else ""),
                "image": IMAGE, "image_id": image_id, "workdir": "/app",
                "problem_statement": statement(p, bg),
                "eval_command": EVAL_CMD, "repo": f"scicode/{p['problem_name']}",
                "split": args.split, "grade_in_place": True, "test_dir": str(tests),
            })
        print(f"{pid} {p['problem_name']}: ok ({len(p['sub_steps'])} steps)")

    manifest = {
        "version": f"scicode-{args.split}-v1",
        "source": "scicode-bench/SciCode (Apache-2.0), HF SciCode1/SciCode, test_data.h5 sha256 48b0272a",
        "tasks": tasks, "dropped": dropped,
    }
    out = WORK / f"manifest-{args.split}.yaml"
    out.write_text(yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True, width=100))
    print(f"wrote {out}: {len(tasks)} tasks, {len(dropped)} dropped")


if __name__ == "__main__":
    main()
