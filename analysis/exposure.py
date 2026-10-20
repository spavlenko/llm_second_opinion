"""Exposure audit: repository source text that reached the advisor verbatim in a brief.

    harness/.venv/bin/python analysis/exposure.py     # needs Docker and the task images

For every consult of the H-case-back runs, the executor-written part of the brief (report,
hypothesis, build or test output, question; not the issue text) is matched against the
repository at the base commit (`git ls-files` in the task image), with whitespace collapsed:

- `lines`, `test_lines`: source lines of 25 or more characters that occur in the text and not
  in the issue text (`test_lines`: those from paths with "test").
- `code_chars`: characters of the text covered by a 40-character window that occurs in the
  source and not in the issue text.

Writes analysis/exposure.csv.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from results import ROOT, RUNS, H, Manifest, load, task_image

MIN, WIN = 25, 40
SETS = {"final-offline": "final", "holdout-offline": "holdout", "live-smoke": "live"}
SECTIONS = [
    "Their report:",
    "What they think the cause is:",
    "Latest build or test output:",
    "Their question:",
]
EXTS = r"\.(h|hpp|hh|ipp|inl|c|cc|cpp|cxx|py|cmake|txt)$"
MARK = "\0FILE "


def norm(s: str) -> str:
    return " ".join(s.split())


class Source:
    def __init__(self, image: str):
        cmd = (
            f"cd /testbed && git ls-files | grep -E '{EXTS}' "
            f'| while read -r f; do printf \'\\0FILE %s\\n\' "$f"; cat "$f"; done'
        )
        out = subprocess.run(
            ["docker", "run", "--rm", "--network", "none", "--entrypoint", "sh"]
            + [image, "-c", cmd],
            capture_output=True,
            check=True,
        ).stdout.decode("utf-8", "replace")
        self.lines: dict[str, bool] = {}  # line -> from a test path
        self.windows: set[str] = set()
        test = False
        for raw in out.splitlines():
            if raw.startswith(MARK):
                test = "test" in raw[len(MARK) :].lower()
                continue
            s = norm(raw)
            if len(s) >= MIN:
                self.lines[s] = self.lines.get(s, True) and test
            self.windows.update(s[i : i + WIN] for i in range(len(s) - WIN + 1))


def split(brief: str) -> tuple[str, dict[str, str]]:
    """The issue text, and the executor-written sections by heading."""
    pat = r"^(" + "|".join(map(re.escape, SECTIONS)) + r")\s*$"
    head, *rest = re.split(pat, brief, flags=re.MULTILINE)
    return head, dict(zip(rest[::2], rest[1::2], strict=True))


def audit(src: Source, issue: str, text: str) -> tuple[int, int, int]:
    t = norm(text)
    hits = [s for s in src.lines if s in t and s not in issue]
    covered = [False] * len(t)
    for i in range(len(t) - WIN + 1):
        w = t[i : i + WIN]
        if w in src.windows and w not in issue:
            covered[i : i + WIN] = [True] * WIN
    return len(hits), sum(src.lines[s] for s in hits), sum(covered)


def main() -> None:
    cache: dict[str, Source] = {}
    out = []
    for name, label in SETS.items():
        run = load(name)
        tasks = run.exp.select(Manifest.from_yaml(run.exp.tasks)).tasks
        images = {t.id: task_image(t) for t in tasks}
        for r in run.rows:
            if r["arm"] != H:
                continue
            path = RUNS / name / r["attempt_dir"] / "advice.jsonl"
            consults = [json.loads(x) for x in path.open()] if path.exists() else []
            if consults and r["task"] not in cache:
                cache[r["task"]] = Source(images[r["task"]])
            for i, c in enumerate(consults):
                issue, parts = split(c["brief"] or "")
                for section, text in parts.items():
                    n, nt, chars = audit(cache[r["task"]], norm(issue), text)
                    row = [label, r["task"], r["seed"], i, section.rstrip(":")]
                    out.append(row + [len(norm(text)), n, nt, chars])
    with (ROOT / "analysis/exposure.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["set", "task", "seed", "consult", "section", "chars"]
            + ["lines", "test_lines", "code_chars"]
        )
        w.writerows(out)
    print(len(out), "rows,", len(cache), "images")


if __name__ == "__main__":
    main()
