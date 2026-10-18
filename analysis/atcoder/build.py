"""Build one image per AtCoder task and write manifest.yaml (special-judge problems dropped)."""

import pathlib
import re
import subprocess

import yaml

ROOT = (
    pathlib.Path(__file__).resolve().parents[2] / "runs/tasks/atcoder-pilot"
)  # gitignored
SPECIAL = re.compile(
    r"any of them|multiple solutions|any one of|may print any|absolute or relative|will be accepted|is accepted",
    re.IGNORECASE,
)
DOCKERFILE = """FROM llm-second-opinion/atcoder:1
COPY samples/ /opt/lso/tests/
COPY limits /opt/lso/tests/limits
COPY PROBLEM.md /testbed/PROBLEM.md
COPY samples/ /testbed/samples/
RUN git init -q && git add -A && git -c user.name=lso -c user.email=lso@localhost commit -qm base
"""
ENV = (
    "`/opt/lso/run-tests` compiles /testbed/solution.cpp with `g++ -std=c++20 -O2` and runs it "
    "on the sample tests (seconds)."
)
tasks, dropped = [], []
for d in sorted(p for p in ROOT.iterdir() if (p / "PROBLEM.md").exists()):
    stmt = (d / "PROBLEM.md").read_text()
    if SPECIAL.search(stmt):
        dropped.append(
            {"id": d.name, "reason": "special judge (several valid outputs)"}
        )
        continue
    image = f"llm-second-opinion/atcoder-{d.name.replace('_', '-')}:1"
    (d / "Dockerfile").write_text(DOCKERFILE)
    subprocess.run(
        ["docker", "build", "-q", "-t", image, str(d)], check=True, capture_output=True
    )
    tasks.append(
        {
            "id": d.name,
            "image": image,
            "workdir": "/testbed",
            "problem_statement": "Write a C++20 program in /testbed/solution.cpp that reads standard input "
            "and writes standard output. It must solve the problem below within the time and memory limits "
            "for all inputs allowed by the constraints, not only the samples. The samples are in "
            "/testbed/samples/.\n\n" + stmt,
            "environment": ENV,
            "test_patch": "",
            "eval_command": "sh /opt/lso/grade",
        }
    )
    print("built", image)
m = {
    "version": "atcoder-pilot-v1",
    "source": "AtCoder ABC472-478 D-G, samples only",
    "tasks": tasks,
    "dropped": dropped,
}
(ROOT / "manifest.yaml").write_text(yaml.safe_dump(m, sort_keys=False, width=100))
print(len(tasks), "tasks,", len(dropped), "dropped")
