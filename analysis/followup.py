"""Follow-up analyses on the frozen logs: the closing verdict as a verifier, a picker, the
A0 or H union, and the exposure audit. No model calls.

    harness/.venv/bin/python analysis/followup.py    # writes docs/results-followup.md

Inputs: the ledgers, `analysis/labels/verdicts.csv` (Kimi's last answer per H run) and
`analysis/exposure.csv` (from `analysis/exposure.py`, which needs Docker and the task images).
"""

from __future__ import annotations

import collections
import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from results import IFACE_TEST, IFACE_V1, ROOT, H, interface_tasks, labels, load, pct

OUT = ROOT / "docs" / "results-followup.md"
SETS = {"final": "final-offline", "holdout": "holdout-offline", "live": "live-smoke"}
VERDICTS = {
    "approve": "Approve (Done)",
    "conditional": "Done, if a named check passes",
    "reject": "Not done (a gap or a contradiction)",
    "advice": "No closing review (last answer is mid-run advice)",
    "none": "No consult",
}
APPROVED = {"approve", "conditional"}


def fisher(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact test for [[a, b], [c, d]]."""
    n, r1, c1 = a + b + c + d, a + b, a + c

    def p(x: int) -> float:
        return math.comb(r1, x) * math.comb(n - r1, c1 - x) / math.comb(n, c1)

    obs = p(a)
    lo, hi = max(0, c1 - (n - r1)), min(r1, c1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs * (1 + 1e-9)))


def frac(k: int, n: int) -> str:
    return f"{k}/{n} ({pct(k / n)})" if n else "-"


def split_row(label: str, keys: list, h: dict, a: dict, v: dict) -> str:
    yes = [k for k in keys if v[k] in APPROVED]
    no = [k for k in keys if v[k] not in APPROVED]
    hy, hn = sum(h[k] for k in yes), sum(h[k] for k in no)
    ay, an = sum(a[k] for k in yes), sum(a[k] for k in no)
    failed = [k for k in keys if not h[k]]
    return (
        f"| {label} | {len({t for t, _ in keys})} "
        f"| {frac(hy, len(yes))} | {frac(hn, len(no))} "
        f"| {fisher(hy, len(yes) - hy, hn, len(no) - hn):.3f} "
        f"| {frac(ay, len(yes))} | {frac(an, len(no))} "
        f"| {fisher(ay, len(yes) - ay, an, len(no) - an):.3f} "
        f"| {frac(sum(v[k] in APPROVED for k in failed), len(failed))} |\n"
    )


def pick_row(label: str, keys: list, h: dict, a: dict, v: dict) -> str:
    pick = sum(h[k] if v[k] in APPROVED else a[k] for k in keys)
    tasks = sorted({t for t, _ in keys})

    def any_(res: dict, t: str) -> bool:
        return any(res[k] for k in keys if k[0] == t)

    n = len(keys)
    return (
        f"| {label} | {len(tasks)} | {n} | {frac(sum(a[k] for k in keys), n)} "
        f"| {frac(sum(h[k] for k in keys), n)} | {frac(pick, n)} "
        f"| {frac(sum(a[k] or h[k] for k in keys), n)} "
        f"| {sum(any_(a, t) for t in tasks)}/{len(tasks)} "
        f"| {sum(any_(h, t) for t in tasks)}/{len(tasks)} "
        f"| {sum(any_(a, t) or any_(h, t) for t in tasks)}/{len(tasks)} |\n"
    )


def main() -> None:
    runs = {s: load(name) for s, name in SETS.items()}
    verdict = {
        (r["set"], r["task"], int(r["seed"])): r["verdict"]
        for r in labels("verdicts.csv")
    }
    source = collections.Counter(r["source"] for r in labels("verdicts.csv"))

    t_verdict = "| Set | Verdict | H runs | H resolved | Paired A0 resolved |\n|---|---|---|---|---|\n"
    t_split = (
        "| Set | Tasks | Approved: H resolved | Not approved: H resolved | Fisher p "
        "| Approved: paired A0 resolved | Not approved: paired A0 resolved | Fisher p "
        "| Failed H runs approved |\n|---|---|---|---|---|---|---|---|---|\n"
    )
    t_pick = (
        "| Set | Tasks | Pairs | A0 | H | Picker | A0 or H (oracle) | Tasks: A0 any | Tasks: H any "
        "| Tasks: A0 or H |\n|---|---|---|---|---|---|---|---|---|---|\n"
    )
    iface = interface_tasks(IFACE_TEST) | interface_tasks(IFACE_V1)
    for s, run in runs.items():
        h, a = run.res[H], run.res["A0"]
        keys = sorted(h.keys() & a.keys())
        v = {k: verdict[(s, *k)] for k in keys}
        for name, label in VERDICTS.items():
            ks = [k for k in keys if v[k] == name]
            if ks:
                t_verdict += (
                    f"| {s} | {label} | {len(ks)} | {frac(sum(h[k] for k in ks), len(ks))} "
                    f"| {frac(sum(a[k] for k in ks), len(ks))} |\n"
                )
        subsets = [("all", keys)]
        if s != "live":  # interface labels exist for the C++ sets only
            subsets += [
                ("logic", [k for k in keys if k[0] not in iface]),
                ("interface", [k for k in keys if k[0] in iface]),
            ]
        for part, ks in subsets:
            t_split += split_row(f"{s}, {part}", ks, h, a, v)
            t_pick += pick_row(f"{s}, {part}", ks, h, a, v)

    exp = list(csv.DictReader((ROOT / "analysis/exposure.csv").open()))
    t_exp = (
        "| Set | Consults | With a source line | Source lines (from test files) "
        "| Most in one brief | Runs with a source line | Text in source windows |\n"
        "|---|---|---|---|---|---|---|\n"
    )
    for s in [*SETS, "all"]:
        rs = [r for r in exp if s in ("all", r["set"])]
        per = collections.Counter()
        for r in rs:
            per[(r["set"], r["task"], r["seed"], r["consult"])] += int(r["lines"])
        lines = sum(per.values())
        test = sum(int(r["test_lines"]) for r in rs)
        chars = sum(int(r["chars"]) for r in rs)
        code = sum(int(r["code_chars"]) for r in rs)
        hit_runs = {k[:3] for k, n in per.items() if n}
        all_runs = {k[:3] for k in per}
        t_exp += (
            f"| {s} | {len(per)} | {frac(sum(1 for n in per.values() if n), len(per))} "
            f"| {lines} ({test}) | {max(per.values())} | {len(hit_runs)}/{len(all_runs)} "
            f"| {code:,} of {chars:,} chars ({100 * code / chars:.1f}%) |\n"
        )

    OUT.write_text(
        f"""# Follow-up analyses (logs only)

Generated by `analysis/followup.py` from the ledgers, `analysis/labels/verdicts.csv` and
`analysis/exposure.csv`; do not edit by hand. No model calls. Exploratory: none of this was
pre-registered.

## Closing verdict as a verifier

Kimi's last answer in each H run, labelled by a rule ({source["rule"]} runs: the answer starts with
"Done" or "Not done") or by hand ({source["hand"]} runs; one coder, not blind). "Approved" is
approve or conditional. The holdout has 4 seeds per task, so its runs are not independent and
its Fisher p is optimistic.

{t_verdict.rstrip()}

{t_split.rstrip()}

## Picker and union

Picker: H's patch if Kimi approved it, otherwise A0's patch from the same (task, seed). It uses
only what a user sees at the end of both runs. "A0 or H" is the oracle: a pair counts if either
run resolved it.

{t_pick.rstrip()}

## Exposure audit: source text in the briefs

What the executor wrote to Kimi (report, hypothesis, build or test output, question; the issue
text excluded), matched against the repository at the base commit with whitespace collapsed.
A source line counts if it has 25 or more characters and occurs in the brief. Source windows
are 40-character windows of the source. Both are upper bounds: of the first 14 holdout briefs
with a match, 1 matched approval-test baselines (test summary lines) and 2 only a file name; the
rest are single statements or declarations (for example
`return m_value.array->operator[](idx);`).

{t_exp.rstrip()}
"""
    )
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
