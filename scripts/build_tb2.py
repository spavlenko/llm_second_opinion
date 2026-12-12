#!/usr/bin/env python3
"""Build and offline-oracle-validate Terminal-Bench 2.0 Verified tasks for llm_second_opinion.

For each task in `.cache/datasets/terminal-bench-2-verified`:
  1. Builds `environment/Dockerfile` natively on arm64 (`tb2-base-<id>:1`).
  2. Wraps it with a small offline verifier layer (`tb2-<id>:1`) using
     `COPY --from=ghcr.io/astral-sh/uv:0.9.5 /uv /opt/tb-uv/uv` and pre-installing the exact
     `-w <pkg>` packages from `tests/test.sh` into `/opt/tb-venv` (never copying `/tests` or
     `/solution` into the image).
  3. Validates 100% offline (`--network=none`):
     - Empty base container + copied `/tests` -> pytest MUST fail (exit != 0).
     - Fresh container + `solution/solve.sh` + copied `/tests` -> pytest MUST pass (exit == 0).
  4. Freezes all validated tasks into a balanced 50/50 `dev`/`test` manifest (`tb2-verified-v1.yaml`).
"""

from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import subprocess
import tempfile
import threading
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from llm_second_opinion.tasks import BlockDumper, Dropped, Manifest, Task

REPO = Path(__file__).resolve().parent.parent
TB2_ROOT = REPO / ".cache/datasets/terminal-bench-2-verified"
WORK_DIR = REPO / "runs/tasks/tb2-verified"
SKIP_CATS = {"machine-learning", "model-training"}
EVAL_CMD = "mkdir -p /logs/verifier && /opt/tb-venv/bin/pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA"
_LOCK = threading.Lock()

# Build-time offline overlays for tasks whose upstream Dockerfile omits runtime tools/packages
# that `solve.sh` otherwise fetches online (baked into the image so runs stay 100% --network=none).
OFFLINE_OVERLAYS: dict[str, str] = {
    "bn-fit-modify": (
        "RUN R -e 'install.packages(\"remotes\", repos=\"https://cloud.r-project.org\"); "
        "remotes::install_version(\"bnlearn\", version=\"4.9\", repos=\"https://cloud.r-project.org\")'\n"
    ),
    "chess-best-move": (
        "RUN apt-get update && apt-get install -y --no-install-recommends stockfish "
        "&& rm -rf /var/lib/apt/lists/* "
        "&& pip3 install --no-cache-dir --break-system-packages numpy==2.3.2 python-chess==1.2.0\n"
    ),
    "git-multibranch": (
        "RUN apt-get update && apt-get install -y --no-install-recommends tmux "
        "&& rm -rf /var/lib/apt/lists/*\n"
    ),
    "make-doom-for-mips": (
        "RUN apt-get update && apt-get install -y --no-install-recommends clang llvm lld "
        "&& rm -rf /var/lib/apt/lists/*\n"
    ),
    "mteb-retrieve": "RUN pip install --no-cache-dir 'transformers<5'\n",
    # Batch 2 offline overlays (bake runtime/test deps into image so runs & grading stay 100% --network=none)
    "configure-git-webserver": (
        "RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "
        "git nginx openssh-server && rm -rf /var/lib/apt/lists/*\n"
    ),
    "dna-assembly": (
        "RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "
        "emboss primer3 && rm -rf /var/lib/apt/lists/*\n"
    ),
    "dna-insert": (
        "RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "
        "emboss primer3 && rm -rf /var/lib/apt/lists/*\n"
    ),
    "merge-diff-arc-agi-task": (
        "RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "
        "git && rm -rf /var/lib/apt/lists/*\n"
    ),
    "log-summary-date-ranges": (
        "RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "
        "grep coreutils && rm -rf /var/lib/apt/lists/*\n"
    ),
    "raman-fitting": (
        "RUN pip install --no-cache-dir scipy==1.16.0 numpy==2.3.1\n"
    ),
    "fix-code-vulnerability": (
        "RUN pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5\n"
    ),
    "headless-terminal": (
        "RUN pip install --no-cache-dir pytest==8.4.1 requests==2.32.5 pytest-json-ctrf==0.3.5\n"
    ),
    "hf-model-inference": (
        "RUN pip install --no-cache-dir pytest==8.4.1 psutil==7.0.0 requests==2.32.4 pytest-json-ctrf==0.3.5\n"
    ),
    "build-cython-ext": (
        "RUN pip install --no-cache-dir setuptools==80.9.0 cython==3.1.3 pytest==8.4.1 pytest-json-ctrf==0.3.5\n"
    ),
    "kv-store-grpc": (
        "RUN pip install --no-cache-dir grpcio==1.73.0 grpcio-tools==1.73.0 pytest==8.4.2 requests==2.32.5 psutil==7.0.0 pytest-json-ctrf==0.3.5\n"
    ),
    "largest-eigenval": (
        "RUN pip install --no-cache-dir --break-system-packages eigenpy==3.10.3 pytest==8.4.1 pytest-json-ctrf==0.3.5\n"
    ),
}

SYSTEM_PYTEST_TASKS = {
    "fix-code-vulnerability",
    "headless-terminal",
    "hf-model-inference",
    "build-cython-ext",
    "kv-store-grpc",
    "largest-eigenval",
}
SYSTEM_EVAL_CMD = "mkdir -p /logs/verifier && python3 -m pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA"


def parse_workdir(dockerfile: str) -> str:
    wd = "/app"
    for line in dockerfile.splitlines():
        m = re.match(r"^\s*WORKDIR\s+(\S+)", line, re.IGNORECASE)
        if m:
            wd = m.group(1)
    return wd


def parse_verifier_spec(test_sh: str) -> tuple[str, list[str]]:
    py_m = re.search(r"uvx[^\n]*(?:\\\n[^\n]*)*?-p\s+([0-9.]+)", test_sh)
    py_ver = py_m.group(1) if py_m else "3.12"
    pkgs = re.findall(r"-w\s+([^\s\\'\"]+)", test_sh)
    if not any(p.startswith("pytest==") or p == "pytest" for p in pkgs):
        pkgs.insert(0, "pytest==8.4.1")
    if not any(p.startswith("pytest-json-ctrf") for p in pkgs):
        pkgs.append("pytest-json-ctrf==0.3.5")
    return py_ver, pkgs


def discover_candidates() -> list[Path]:
    out = []
    for d in sorted(p for p in TB2_ROOT.iterdir() if p.is_dir() and (p / "task.toml").exists()):
        if any(
            f.is_file() and f.read_bytes()[:36].startswith(b"version https://git-lfs.github.com")
            for f in (d / "environment").rglob("*")
        ):
            continue
        cfg = tomllib.loads((d / "task.toml").read_text())
        meta = cfg.get("metadata") or {}
        if meta.get("difficulty") not in ("medium", "hard") or meta.get("category") in SKIP_CATS:
            continue
        df = (d / "environment/Dockerfile").read_text(errors="replace")
        if any(w in df.lower() for w in ("amd64", "x86_64", "nvidia", "cuda", "chromium", "playwright")):
            continue
        tsh = (d / "tests/test.sh").read_text(errors="replace")
        if "uvx" not in tsh:
            continue
        sol_path = d / "solution/solve.sh"
        if not sol_path.exists():
            continue
        sol = sol_path.read_text(errors="replace")
        if any(w in sol for w in ("curl ", "wget ", "apt-get install", "pip install", "git clone http")):
            continue
        out.append(d)
    return out


def run_offline_check(
    image: str, workdir: str, tests_dir: Path, solve_dir: Path | None, timeout_s: int, eval_cmd: str = EVAL_CMD
) -> tuple[int, str]:
    cid = subprocess.check_output(
        ["docker", "create", "--network=none", "--cpus=4", "--memory=4g", "-w", workdir, image, "sleep", "3600"],
        text=True,
    ).strip()
    try:
        subprocess.run(["docker", "start", cid], check=True, stdout=subprocess.DEVNULL)
        sol_out = ""
        if solve_dir is not None:
            subprocess.run(["docker", "exec", cid, "mkdir", "-p", "/solution"], check=True)
            subprocess.run(["docker", "cp", f"{solve_dir}/.", f"{cid}:/solution"], check=True)
            sr = subprocess.run(
                ["docker", "exec", "-w", workdir, cid, "bash", "/solution/solve.sh"],
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            sol_out = f"=== solve.sh (exit {sr.returncode}) ===\n{sr.stdout}{sr.stderr}\n"
            subprocess.run(["docker", "exec", cid, "rm", "-rf", "/solution"], check=False)
            if sr.returncode != 0:
                return sr.returncode, sol_out
        subprocess.run(["docker", "exec", cid, "mkdir", "-p", "/tests", "/logs/verifier"], check=True)
        subprocess.run(["docker", "cp", f"{tests_dir}/.", f"{cid}:/tests"], check=True)
        tr = subprocess.run(
            ["docker", "exec", "-w", workdir, cid, "sh", "-lc", eval_cmd],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        return tr.returncode, sol_out + f"=== pytest (exit {tr.returncode}) ===\n{tr.stdout}{tr.stderr}"
    except subprocess.TimeoutExpired:
        return 124, "TIMEOUT"
    finally:
        subprocess.run(["docker", "rm", "-f", cid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def build_and_validate(task_dir: Path, timeout_s: int = 300) -> dict:
    tid = task_dir.name
    logs = WORK_DIR / tid
    logs.mkdir(parents=True, exist_ok=True)
    cfg = tomllib.loads((task_dir / "task.toml").read_text())
    meta = cfg.get("metadata") or {}
    df_text = (task_dir / "environment/Dockerfile").read_text(errors="replace")
    workdir = parse_workdir(df_text)
    py_ver, pkgs = parse_verifier_spec((task_dir / "tests/test.sh").read_text(errors="replace"))

    base_tag = f"llm-second-opinion/tb2-base-{tid}:1"
    final_tag = f"llm-second-opinion/tb2-{tid}:1"
    t0 = time.monotonic()

    # 1. Build upstream base image
    with (logs / "build-base.log").open("w") as out:
        r = subprocess.run(
            ["docker", "build", "--provenance=false", "-t", base_tag, str(task_dir / "environment")],
            stdout=out,
            stderr=subprocess.STDOUT,
            timeout=timeout_s,
        )
    if r.returncode != 0:
        return {"status": "dropped", "reason": "base_build_failed", "detail": str(logs / "build-base.log")}

    # 2. Wrap with offline verifier venv (no /tests or /solution inside!)
    overlay = OFFLINE_OVERLAYS.get(tid, "")
    use_sys_pytest = tid in SYSTEM_PYTEST_TASKS
    eval_cmd = SYSTEM_EVAL_CMD if use_sys_pytest else EVAL_CMD
    if use_sys_pytest:
        wrapper_df = f"FROM {base_tag}\n{overlay}"
    else:
        pkg_args = " ".join(f'"{p}"' for p in pkgs)
        wrapper_df = (
            f"FROM {base_tag}\n"
            f"{overlay}"
            f"COPY --from=ghcr.io/astral-sh/uv:0.9.5 /uv /opt/tb-uv/uv\n"
            f"RUN /opt/tb-uv/uv venv /opt/tb-venv --python {py_ver} --managed-python "
            f"&& /opt/tb-uv/uv pip install --python /opt/tb-venv/bin/python --no-cache {pkg_args}\n"
        )
    with tempfile.TemporaryDirectory(prefix=f"tb2-{tid}-") as tmp:
        ctx = Path(tmp)
        (ctx / "Dockerfile").write_text(wrapper_df)
        iidfile = ctx / "iid"
        with (logs / "build-wrap.log").open("w") as out:
            r = subprocess.run(
                ["docker", "build", "--provenance=false", "-t", final_tag, "--iidfile", str(iidfile), str(ctx)],
                stdout=out,
                stderr=subprocess.STDOUT,
                timeout=timeout_s,
            )
        if r.returncode != 0:
            subprocess.run(["docker", "rmi", "-f", base_tag], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"status": "dropped", "reason": "wrap_build_failed", "detail": str(logs / "build-wrap.log")}
        image_id = iidfile.read_text().strip()
    build_s = round(time.monotonic() - t0, 1)
    # Untag intermediate base image (layers remain shared with final_tag)
    subprocess.run(["docker", "rmi", "-f", base_tag], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 3. Validate offline: base must FAIL, oracle solve.sh must PASS
    t1 = time.monotonic()
    rc_base, out_base = run_offline_check(final_tag, workdir, task_dir / "tests", None, timeout_s, eval_cmd)
    (logs / "validate-base.log").write_text(out_base)
    if rc_base == 0:
        subprocess.run(["docker", "rmi", "-f", final_tag], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"status": "dropped", "reason": "base_already_passes", "detail": "empty container passed tests"}

    rc_oracle, out_oracle = run_offline_check(
        final_tag, workdir, task_dir / "tests", task_dir / "solution", timeout_s, eval_cmd
    )
    (logs / "validate-oracle.log").write_text(out_oracle)
    test_s = round(time.monotonic() - t1, 1)
    if rc_oracle != 0:
        subprocess.run(["docker", "rmi", "-f", final_tag], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {
            "status": "dropped",
            "reason": "oracle_failed",
            "detail": f"exit {rc_oracle}; see {logs / 'validate-oracle.log'}",
        }

    return {
        "status": "kept",
        "image": final_tag,
        "image_id": image_id,
        "workdir": workdir,
        "difficulty": meta.get("difficulty", "medium"),
        "category": meta.get("category", "unknown"),
        "eval_command": eval_cmd,
        "build_s": build_s,
        "test_s": test_s,
    }


def save_records(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True))
    tmp.replace(path)


def freeze_manifest(
    records: dict[str, dict],
    out_path: Path,
    version: str = "tb2-verified-v1",
    keep_splits_path: Path | None = None,
    new_to_test: bool = False,
) -> None:
    kept_tasks: list[Task] = []
    dropped: list[Dropped] = []
    fixed_splits: dict[str, str] = {}
    if keep_splits_path and keep_splits_path.exists():
        prev = yaml.safe_load(keep_splits_path.read_text())
        fixed_splits = {t["id"]: t["split"] for t in prev.get("tasks", []) if t.get("split")}
    by_diff: dict[str, list[str]] = {"hard": [], "medium": []}
    for tid, rec in sorted(records.items()):
        if rec.get("status") != "kept":
            dropped.append(Dropped(id=tid, reason=rec.get("reason", "failed"), detail=rec.get("detail", "")))
            continue
        if tid not in fixed_splits:
            by_diff.setdefault(rec.get("difficulty", "medium"), []).append(tid)
    splits: dict[str, str] = dict(fixed_splits)
    for diff, ids in sorted(by_diff.items()):
        ids = sorted(ids)
        random.Random(f"{version}:{diff}:0").shuffle(ids)
        n_test = len(ids) if new_to_test else len(ids) // 2
        for i in ids[:n_test]:
            splits[i] = "test"
        for i in ids[n_test:]:
            splits[i] = "dev"
    for tid, rec in sorted(records.items()):
        if rec.get("status") != "kept":
            continue
        td = TB2_ROOT / tid
        inst = (td / "instruction.md").read_text(errors="replace").replace("\r\n", "\n").strip() + "\n"
        rel_tests = (td / "tests").relative_to(REPO).as_posix()
        kept_tasks.append(
            Task(
                id=tid,
                image=rec["image"],
                image_id=rec["image_id"],
                workdir=rec["workdir"],
                problem_statement=inst,
                eval_command=rec.get("eval_command") or EVAL_CMD,
                repo=f"tb2/{rec.get('category', 'general')}",
                split=splits[tid],
                grade_in_place=True,
                test_dir=str((REPO / rel_tests).resolve()),
            )
        )
    if not kept_tasks:
        return
    m = Manifest(
        version=version,
        source="zai-org/terminal-bench-2-verified@2d28949d016330454060a57343405330633622b8",
        tasks=kept_tasks,
        dropped=dropped,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(yaml.dump(m.model_dump(mode="json"), Dumper=BlockDumper, sort_keys=False, allow_unicode=True))
    n_dev = sum(t.split == "dev" for t in kept_tasks)
    n_test = sum(t.split == "test" for t in kept_tasks)
    print(f"Froze {len(kept_tasks)} tasks (dev={n_dev}, test={n_test}), {len(dropped)} dropped -> {out_path}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--parallel", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--freeze", type=Path, default=None)
    ap.add_argument("--version", type=str, default="tb2-verified-v1")
    ap.add_argument("--keep-splits", type=Path, default=None)
    ap.add_argument("--new-to-test", action="store_true")
    args = ap.parse_args()

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    rec_path = WORK_DIR / "records.json"
    records: dict[str, dict] = json.loads(rec_path.read_text()) if rec_path.exists() else {}

    if args.only:
        cands = [TB2_ROOT / name for name in args.only if (TB2_ROOT / name / "task.toml").exists()]
    else:
        cands = discover_candidates()
    if not args.rebuild:
        cands = [c for c in cands if c.name not in records]

    print(f"Building & oracle-validating {len(cands)} Terminal-Bench 2.0 task(s), parallel={args.parallel}")

    def one(td: Path) -> None:
        try:
            rec = build_and_validate(td, timeout_s=args.timeout)
        except Exception as e:  # noqa: BLE001
            rec = {"status": "dropped", "reason": "exception", "detail": f"{type(e).__name__}: {e}"}
        with _LOCK:
            records[td.name] = rec
            save_records(rec_path, records)
        st = f"kept ({rec['build_s']}s build, {rec['test_s']}s oracle)" if rec["status"] == "kept" else f"dropped ({rec.get('reason')})"
        print(f"  {td.name}: {st}", flush=True)

    with ThreadPoolExecutor(args.parallel) as pool:
        list(pool.map(one, cands))

    kept = sum(r.get("status") == "kept" for r in records.values())
    print(f"Summary: {kept} kept, {len(records) - kept} dropped ({rec_path})")
    if args.freeze:
        freeze_manifest(
            records,
            args.freeze,
            version=args.version,
            keep_splits_path=args.keep_splits,
            new_to_test=args.new_to_test,
        )


if __name__ == "__main__":
    main()
