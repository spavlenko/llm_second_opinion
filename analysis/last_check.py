"""The agent's last own test run before it stopped, as a free verifier. No model calls.

    harness/.venv/bin/python analysis/last_check.py    # prints the tables

For each counted A0 and H item: the last `/opt/lso/run-tests` output in `pi.jsonl` (ctest
summary or the build-failed notice), classed pass or fail; none if the agent never ran it.
A check flags a run whose last own test run failed. Exploratory: not pre-registered.
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from followup import APPROVED, SETS, frac
from results import RUNS, H, labels, load

CTEST = re.compile(r"\d+% tests passed, (\d+) tests? failed out of \d+")


def last_check(item: Path) -> str:
    starts, last = {}, "none"
    for line in (item / "pi.jsonl").open():
        e = json.loads(line)
        if e["type"] == "tool_execution_start":
            starts[e["toolCallId"]] = e
        elif e["type"] == "tool_execution_end" and e.get("toolName") == "bash":
            cmd = (starts.get(e["toolCallId"], {}).get("args") or {}).get("command", "")
            out = "".join(
                c.get("text", "") for c in (e.get("result") or {}).get("content") or []
            )
            failed = CTEST.findall(out)
            built_not = "run-tests: build failed" in out
            if "run-tests" in cmd and (failed or built_not):
                last = "fail" if built_not or int(failed[-1]) else "pass"
    return last


def main() -> None:
    verdict = {
        (r["set"], r["task"], int(r["seed"])): r["verdict"]
        for r in labels("verdicts.csv")
    }
    for s, name in SETS.items():
        run = load(name)
        print(f"\n## {s}\n")
        print("| Arm | Exit | Last check | Runs | Resolved | H approved by Kimi |")
        print("|---|---|---|---|---|---|")
        cells = collections.defaultdict(list)
        for r in run.rows:
            k = (r["task"], r["seed"])
            if r["arm"] not in ("A0", H) or k not in run.res[r["arm"]]:
                continue
            exit_ = "finished" if r["exit_reason"] == "finished" else "stopped"
            check = last_check(RUNS / name / r["attempt_dir"])
            cells[(r["arm"], exit_, check)].append(
                (run.res[r["arm"]][k], verdict.get((s, *k)) in APPROVED)
            )
        for (arm, exit_, check), xs in sorted(cells.items()):
            ap = f"{sum(a for _, a in xs)}" if arm == H else ""
            print(
                f"| {arm} | {exit_} | {check} | {len(xs)} | {frac(sum(x for x, _ in xs), len(xs))} | {ap} |"
            )


if __name__ == "__main__":
    main()
