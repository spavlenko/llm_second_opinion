"""Study 3: build one image per validated AtCoder task, split dev/test, write the manifest.

Tasks come from ATCODER_ROOT, default runs/tasks/atcoder-v3 (gitignored; AtCoder owns the statements). A task is used
only if hidden.py validated it (validation.json) and it has no DROPPED file. The split is a
seeded shuffle stratified by problem letter, so it is fixed before any agent run.
"""

import json
import os
import pathlib
import random
import subprocess

import yaml

ROOT = pathlib.Path(os.environ.get("ATCODER_ROOT", pathlib.Path(__file__).resolve().parents[2] / "runs/tasks/atcoder-v3"))
HERE = pathlib.Path(__file__).resolve().parent
BASE = "llm-second-opinion/atcoder:3"
N_DEV = int(os.environ.get("N_DEV", 15))
VERSION = os.environ.get("VERSION", "atcoder-v3")
SOURCE = os.environ.get("SOURCE", "AtCoder ABC472-488 E-G; hidden tests built by analysis/atcoder/hidden.py")
DOCKERFILE = f"""FROM {BASE}
COPY samples/ /opt/lso/tests/
COPY limits /opt/lso/tests/limits
COPY PROBLEM.md /testbed/PROBLEM.md
COPY samples/ /testbed/samples/
RUN git init -q && git add -A && git -c user.name=lso -c user.email=lso@localhost commit -qm base
"""
ENV = (
    "`/opt/lso/run-tests` compiles /testbed/solution.cpp with `g++ -std=gnu++23 -O2` and runs it "
    "on the sample tests (seconds). The AtCoder Library is installed (`#include <atcoder/all>`)."
)
PROMPT = (
    "Write a C++ program (GNU C++23) in /testbed/solution.cpp that reads standard input and writes "
    "standard output. It must solve the problem below within the time and memory limits for all "
    "inputs allowed by the constraints, not only the samples: it will be graded on hidden tests, "
    "including maximum-size ones. The samples are in /testbed/samples/.\n\n"
)

subprocess.run(["docker", "build", "-q", "-f", HERE / "Dockerfile.v3", "-t", BASE, HERE], check=True)
ok, dropped = [], []
for d in sorted(p for p in ROOT.iterdir() if (p / "PROBLEM.md").exists()):
    if (d / "DROPPED").exists():
        dropped.append({"id": d.name, "reason": (d / "DROPPED").read_text().strip()})
    elif (d / "validation.json").exists() and json.loads((d / "validation.json").read_text())["ok"]:
        ok.append(d)
    else:
        dropped.append({"id": d.name, "reason": "not validated"})

rng = random.Random("study3-split-v1")
dev = set()
by_letter = {}
for d in ok:
    by_letter.setdefault(d.name[-1], []).append(d.name)
order = []
for letter in sorted(by_letter):
    names = sorted(by_letter[letter]); rng.shuffle(names); order.append(names)
i = 0
while len(dev) < min(N_DEV, len(ok)):   # round-robin over letters keeps E/F/G proportions close
    names = order[i % len(order)]
    if names: dev.add(names.pop())
    i += 1

tasks = []
for d in ok:
    image = f"llm-second-opinion/atcoder-{d.name.replace('_', '-')}:3"
    (d / "Dockerfile").write_text(DOCKERFILE)
    subprocess.run(["docker", "build", "-q", "-t", image, str(d)], check=True, capture_output=True)
    v = json.loads((d / "validation.json").read_text())
    tasks.append({
        "id": d.name,
        "image": image,
        "workdir": "/testbed",
        "split": "dev" if d.name in dev else "test",
        "grade_in_place": True,
        "test_dir": f"{d.name}/hidden",
        "problem_statement": PROMPT + (d / "PROBLEM.md").read_text(),
        "environment": ENV,
        "test_patch": "",
        "eval_command": "sh /opt/lso/grade",
    })
    print("built", image, tasks[-1]["split"], v["tests"], "tests")
m = {
    "version": VERSION,
    "source": SOURCE,
    "tasks": tasks,
    "dropped": dropped,
}
(ROOT / "manifest.yaml").write_text(yaml.safe_dump(m, sort_keys=False, width=100))
print(len(tasks), "tasks (", sum(t["split"] == "dev" for t in tasks), "dev ),", len(dropped), "dropped")
