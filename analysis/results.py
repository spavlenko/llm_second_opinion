"""Frozen results: every number the write-up quotes, rebuilt from the ledgers and the hand labels.

    harness/.venv/bin/python analysis/results.py     # writes docs/results-final.md, docs/figures/

Pairing, the bootstrap over tasks and McNemar's exact test are the harness's own
(`llm_second_opinion.report`), so the numbers match `bench report`.
"""

from __future__ import annotations

import collections
import csv
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from llm_second_opinion.config import Experiment
from llm_second_opinion.ledger import Ledger
from llm_second_opinion.report import (
    Paired,
    _fill_diff,
    current_rows,
    outcomes,
    recorded_hashes,
    wilson_interval,
)
from llm_second_opinion.runner import task_image
from llm_second_opinion.tasks import Manifest

ROOT = Path(__file__).resolve().parent.parent
RUNS = Path(os.environ.get("LSO_RUNS", ROOT / "runs"))  # or the unpacked data archive
OUT = ROOT / "docs" / "results-final.md"
FIGS = ROOT / "docs" / "figures"
IFACE_TEST = ROOT / "tasks/manifests/mswe-full-cpp-v1-offline2-interface.yaml"
IFACE_V1 = ROOT / "tasks/manifests/mswe-full-cpp-v1-interface.yaml"
H = "H-case-back"
PRICE_IN, PRICE_OUT = 5.0, 15.0  # Kimi K3 list price, USD per 1M tokens


class Placeholders(dict):
    """Every ${VAR} in an experiment file resolves to a placeholder: the analysis calls no
    endpoint, so it needs no `.env`."""

    def __contains__(self, name: object) -> bool:
        return True

    def __getitem__(self, name: str) -> str:
        return f"unset-{name}"


@dataclass
class Run:
    exp: Experiment
    rows: list[dict]  # current-config rows only
    res: dict[str, dict[tuple, bool]]  # arm -> (task, seed) -> resolved


def load(name: str) -> Run:
    exp = Experiment.from_yaml(ROOT / "experiments" / f"{name}.yaml", Placeholders())
    ledger = Ledger(RUNS / exp.name / "ledger.sqlite")
    rows = ledger.rows(exp.name)
    hashes = recorded_hashes(exp, ledger.fingerprints(exp.name))
    images = {
        t.id: task_image(t) for t in exp.select(Manifest.from_yaml(exp.tasks)).tasks
    }
    return Run(
        exp,
        current_rows(exp, rows, hashes, images),
        outcomes(exp, rows, hashes, images),
    )


def interface_tasks(path: Path) -> set[str]:
    return {t for t, names in (yaml.safe_load(path.read_text()) or {}).items() if names}


def pair(run: Run, arm: str, keep=lambda task: True, base: str = "A0") -> Paired:
    mine, other = run.res.get(arm, {}), run.res.get(base, {})
    keys = sorted(k for k in mine.keys() & other.keys() if keep(k[0]))
    p = Paired(arm, base)
    if keys:
        _fill_diff(p, keys, mine, other, 10_000)
    return p


def pct(x: float | None) -> str:
    return "-" if x is None else f"{100 * x:.0f}%"


def pt(x: float | None) -> str:
    return "-" if x is None else f"{100 * x:+.0f}"


def pair_row(label: str, p: Paired) -> str:
    a, h = round(p.baseline_rate * p.pairs), round(p.rate * p.pairs)
    ci = f"{pt(p.diff_ci_low)}..{pt(p.diff_ci_high)}"
    return (
        f"| {label} | {p.tasks} | {p.pairs} | {a}/{p.pairs} ({pct(p.baseline_rate)}) "
        f"| {h}/{p.pairs} ({pct(p.rate)}) | {pt(p.diff)} | {ci} | {p.wins}/{p.losses} "
        f"| {p.mcnemar_p:.3f} |"
    )


PAIR_HEAD = (
    "| Comparison | Tasks | Pairs | A0 | H | Diff (pt) | 95% CI | H-only/A0-only | McNemar p |\n"
    "|---|---|---|---|---|---|---|---|---|"
)


def solo(run: Run, arm: str = "A0") -> str:
    r = run.res.get(arm, {})
    n, k = len(r), sum(r.values())
    lo, hi = wilson_interval(k, n)
    return f"{k}/{n} ({pct(k / n)}, Wilson 95% {pct(lo)}..{pct(hi)})"


def spend(run: Run, arm: str) -> dict[str, float]:
    rows = [r for r in run.rows if r["arm"] == arm and r["status"] == "done"]
    inp = sum(r["advisor_prompt_tokens"] or 0 for r in rows)
    outp = sum(r["advisor_completion_tokens"] or 0 for r in rows)
    usd = (inp * PRICE_IN + outp * PRICE_OUT) / 1e6  # one price for every run
    return {"items": len(rows), "tokens": inp + outp, "usd": usd}


def exits(run: Run, arm: str) -> str:
    rows = [r for r in run.rows if r["arm"] == arm and r["status"] == "done"]
    c = collections.Counter(r["exit_reason"] for r in rows)
    bf = sum(bool(r["build_failed"]) for r in rows)
    parts = ", ".join(f"{k} {v}" for k, v in c.most_common())
    return f"{parts}; build failed {bf}/{len(rows)}"


def labels(name: str) -> list[dict[str, str]]:
    return list(
        csv.DictReader((ROOT / "analysis/labels" / name).read_text().splitlines())
    )


def consult_table() -> str:
    rows = labels("consults.csv")
    names = {
        "C": "Confirm",
        "K": "Check (evidence gap, extra test, 'not done')",
        "P_p": "Change of plan from the advisor's prior or the issue",
        "R": "Change of plan from upstream recall",
        "P_e": "Change of plan from the executor's local evidence",
        "E": "Empty answer",
    }
    count = collections.Counter(r["label"] for r in rows)
    t1 = "| Label | Consults |\n|---|---|\n" + "\n".join(
        f"| {names[k]} (`{k}`) | {count[k]} |" for k in names
    )
    t1 += f"\n| Total | {len(rows)} |"
    return t1


def item_categories(runs: dict[str, Run]) -> str:
    """Per H item with consults: the strongest thing the advisor did, against the paired A0."""
    by_item = collections.defaultdict(list)
    for r in labels("consults.csv"):
        by_item[(r["set"], r["task"], int(r["seed"]))].append(r["label"])

    def cat(ls: list[str]) -> str:
        if "P_p" in ls or "R" in ls:
            return "Advisor changed the plan (prior or recall)"
        if "P_e" in ls:
            return "Plan changed from local evidence only"
        if "K" in ls:
            return "Advisor checked, did not change the plan"
        return "Advisor only confirmed"

    tab = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for (s, t, seed), ls in by_item.items():
        run = runs[s]
        a, h = run.res["A0"].get((t, seed)), run.res[H].get((t, seed))
        if a is None or h is None:
            continue
        x = tab[cat(ls)]
        x[0] += 1
        x[1] += a
        x[2] += h
        x[3] += h and not a
        x[4] += a and not h
    out = (
        "| Item type | Items | A0 | H | H-only | A0-only |\n|---|---|---|---|---|---|\n"
    )
    for k, x in sorted(tab.items(), key=lambda kv: -kv[1][0]):
        out += f"| {k} | {x[0]} | {x[1]} | {x[2]} | {x[3]} | {x[4]} |\n"
    return out.rstrip()


def discordant_table(runs: dict[str, Run]) -> tuple[str, list[tuple[str, str, int]]]:
    rows = labels("discordant.csv")
    for r in rows:  # the labels must match the ledgers
        run, key = runs[r["set"]], (r["task"], int(r["seed"]))
        a, h = run.res["A0"][key], run.res[H][key]
        if (r["winner"] == "A0") != (a and not h) or (r["winner"] == "H") != (
            h and not a
        ):
            sys.exit(f"discordant label does not match the ledger: {r}")
    c = collections.Counter((r["winner"], r["mechanism"]) for r in rows)
    out = "| Winner | Mechanism | Pairs |\n|---|---|---|\n"
    for (w, m), n in sorted(c.items(), key=lambda kv: (kv[0][0], -kv[1])):
        out += f"| {w} | {m} | {n} |\n"
    return out.rstrip(), [(w, m, n) for (w, m), n in c.items()]


def figures(forest: list[tuple[str, Paired]], mech: list[tuple[str, str, int]]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = (
        "lso"  # stable ids: a rebuild gives the same file
    )
    import matplotlib.pyplot as plt

    FIGS.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 0.45 * len(forest) + 1))
    for i, (label, p) in enumerate(reversed(forest)):
        ax.errorbar(
            100 * p.diff,
            i,
            xerr=[[100 * (p.diff - p.diff_ci_low)], [100 * (p.diff_ci_high - p.diff)]],
            fmt="o",
            color="black",
            capsize=3,
        )
    ax.axvline(0, color="grey", lw=0.8)
    ax.set_yticks(range(len(forest)), [label for label, _ in reversed(forest)])
    ax.set_xlabel("H - A0, resolved rate (pt), 95% bootstrap CI over tasks")
    fig.tight_layout()
    fig.savefig(FIGS / "paired-diff.svg", metadata={"Date": None})
    fig.savefig(FIGS / "paired-diff.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    mech = sorted(mech, key=lambda x: (x[0], x[2]))
    ax.barh(
        [f"{m} ({w} win)" for w, m, _ in mech],
        [n for *_, n in mech],
        color=["#c44" if w == "A0" else "#48c" for w, *_ in mech],
    )
    ax.set_xlabel("discordant pairs")
    fig.tight_layout()
    fig.savefig(FIGS / "discordant-mechanisms.svg", metadata={"Date": None})
    fig.savefig(FIGS / "discordant-mechanisms.png", dpi=150)
    plt.close(fig)


def main() -> None:
    final, hold, t120 = (
        load("final-offline"),
        load("holdout-offline"),
        load("holdout-offline-t120"),
    )
    iface, live = load("interface-given"), load("live-smoke")
    facts, atc = load("facts-dev"), load("atcoder-pilot")
    gold_test = load("gold-offline-test")
    it, iv1 = interface_tasks(IFACE_TEST), interface_tasks(IFACE_V1)

    forest = [
        ("final: all (confirmatory)", pair(final, H)),
        ("final: logic", pair(final, H, lambda t: t not in it)),
        ("final: interface", pair(final, H, lambda t: t in it)),
        ("holdout: all", pair(hold, H)),
        ("holdout: logic", pair(hold, H, lambda t: t not in iv1)),
        ("holdout: interface", pair(hold, H, lambda t: t in iv1)),
        ("holdout, 120 turns", pair(t120, H)),
        ("interface given", pair(iface, H)),
        ("live-smoke (Python)", pair(live, H)),
    ]
    runs = {"final": final, "holdout": hold, "live": live}
    disc, mech = discordant_table(runs)
    figures(forest, mech)

    cost = []
    for name, run in [("final-offline", final), ("holdout-offline", hold),
                      ("holdout-offline-t120", t120), ("interface-given", iface),
                      ("live-smoke", live)]:  # fmt: skip
        s = spend(run, H)
        if s["items"]:
            cost.append(
                f"| {name} | {s['items']} | {s['tokens'] / 1e6:.2f}M | {s['tokens'] / s['items'] / 1e3:.1f}k "
                f"| ${s['usd']:.2f} | ${s['usd'] / s['items']:.3f} |"
            )

    md = f"""# Results (frozen)

Generated by `analysis/results.py` from `runs/*/ledger.sqlite` and `analysis/labels/`; do not
edit by hand. Executor Qwen3.8 27B (local, pi), advisor Kimi K3 (prose only, no source code).
A0 = executor alone, H = H-case-back. Pairs are (task, seed); the CI is a paired bootstrap over
tasks (10,000 resamples, seed 0); McNemar is exact and two-sided. Interface tasks: the hidden
tests need a name only the upstream fix brings in (`bench tasks interface`, labelled before the
runs); logic tasks are the rest.

## Confirmatory: `final-offline` (pre-registered, `test` split)

63 unscreened `test` tasks, offline, seed 0 only: seed 1 was pre-registered but not run, because
access to the executor model ended (spec, 2026-10-14). Seed 0 was read before seed 1 was due.
Gold patches pass offline: {solo(gold_test, gold_test.exp.arms[0].name)}.

{PAIR_HEAD}
{pair_row("All tasks (main test)", forest[0][1])}
{pair_row("Logic tasks", forest[1][1])}
{pair_row("Interface tasks", forest[2][1])}

## Exploratory: holdout and follow-ups (`dev` split)

The 20 holdout tasks were screened as signal tasks (A0 resolved at most 1/3, the full-context
advisor arm A4 at least 2/3), which favours H. `holdout-offline-t120` reruns the 18 pairs that
stopped at 80 turns in either arm with 120 turns and 60 minutes. `interface-given` gives the
executor the declarations the hidden tests use (never sent to the advisor). `live-smoke` is
Python (SWE-bench-Live, after both model cutoffs).

{PAIR_HEAD}
{pair_row("holdout-offline: all", forest[3][1])}
{pair_row("holdout-offline: logic", forest[4][1])}
{pair_row("holdout-offline: interface", forest[5][1])}
{pair_row("holdout-offline-t120", forest[6][1])}
{pair_row("interface-given", forest[7][1])}
{pair_row("live-smoke", forest[8][1])}

![Paired differences](figures/paired-diff.svg)

## Single-arm runs

| Run | A0 resolved |
|---|---|
| `facts-dev` (40 other `dev` tasks, 2 seeds; H arms not run) | {solo(facts)} |
| `atcoder-pilot` (22 AtCoder ABC472-478 D-G, samples only: an upper bound) | {solo(atc)} |

## How runs end

| Run | Arm | Exit reasons |
|---|---|---|
| final-offline | A0 | {exits(final, "A0")} |
| final-offline | H | {exits(final, H)} |
| holdout-offline | A0 | {exits(hold, "A0")} |
| holdout-offline | H | {exits(hold, H)} |

## Advisor cost (Kimi K3, H items)

At the list price $5 / $15 per 1M input / output tokens; cached input billed as input (an
upper bound). The executor is local and costs nothing per token.

| Run | H items | Kimi tokens | Per item | USD | USD per item |
|---|---|---|---|---|---|
{chr(10).join(cost)}

## Mechanism (hand labels: one coder, not blind)

Every advisor answer in the H runs of `final-offline`, `holdout-offline` and `live-smoke`:

{consult_table()}

Per H item with at least one consult, the strongest advisor action, against the paired A0:

{item_categories(runs)}

The {sum(n for *_, n in mech)} discordant pairs of the same runs, by mechanism (checked
against the ledgers when this file is built):

{disc}

![Discordant pairs by mechanism](figures/discordant-mechanisms.svg)
"""
    OUT.write_text(md)
    print(f"wrote {OUT.relative_to(ROOT)} and {FIGS.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
