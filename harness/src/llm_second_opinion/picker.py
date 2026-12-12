"""`L-best3`: one of several local attempts, picked with what the agent's machine can see.

Each candidate patch gets a local check in a fresh task container: the patch applied, then
the repository's own tests (`run_tests` without the hidden test patch). The base commit gets
the same check once per task, so a candidate is judged by the visible tests it breaks. The
rules see `Visible` only: never the grade, which scores the pick afterwards.
"""

from __future__ import annotations

import json
import random
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from llm_second_opinion.grading import run_tests
from llm_second_opinion.runtime import Container
from llm_second_opinion.tasks import Task

LOCAL_CHECK = "local-check.json"  # in the attempt directory
BASE_DIR = "local-base"  # runs/<experiment>/local-base/<task>.json


def local_check(box: Container, task: Task, patch: str, timeout_s: float) -> dict[str, Any]:
    """Apply `patch` (none: the base commit) and run the repository's own tests."""
    patches = [("patch_failed", patch)] if patch.strip() else []
    parser = task.tests.parser if task.tests else None
    g = run_tests(box, task, patches, timeout_s, parser=parser, test_patch=False)
    return {
        "applied": g.reason != "patch_failed",
        "build_failed": g.build_failed,
        "timed_out": g.reason == "timeout",
        "passed": sorted(t for t, o in g.tests.items() if o == "passed"),
        "failed": sorted(t for t, o in g.tests.items() if o != "passed"),
        "duration_s": round(g.duration_s, 1),
    }


@dataclass(frozen=True)
class Visible:
    """What a picker may use about one candidate."""

    seed: int
    empty: bool
    check: dict[str, Any]
    reasoning_tokens: int

    def broken(self, base: dict[str, Any]) -> int:
        """Tests that pass on the base commit and not with the patch (not run counts)."""
        return len(set(base["passed"]) - set(self.check["passed"]))

    def usable(self) -> bool:
        return not self.empty and self.check["applied"] and not self.check["timed_out"]


def _first_usable(cands: list[Visible]) -> list[Visible]:
    return [c for c in cands if c.usable()] or cands


def pick_local(cands: list[Visible], base: dict[str, Any]) -> Visible:
    """The primary rule, fixed before the gate's runs were seen: a usable patch that builds,
    with the fewest broken visible tests, then the least reasoning, then the lowest seed."""
    return min(
        _first_usable(cands),
        key=lambda c: (c.check["build_failed"], c.broken(base), c.reasoning_tokens, c.seed),
    )


def pick_least_reasoning(cands: list[Visible], base: dict[str, Any]) -> Visible:
    return min(_first_usable(cands), key=lambda c: (c.reasoning_tokens, c.seed))


def pick_builds_then_random(cands: list[Visible], base: dict[str, Any]) -> Visible:
    pool = _first_usable(cands)
    pool = [c for c in pool if not c.check["build_failed"]] or pool
    return random.Random(str([c.seed for c in cands])).choice(pool)


RULES = {
    "local": pick_local,
    "least reasoning": pick_least_reasoning,
    "builds, then random": pick_builds_then_random,
}


@dataclass(frozen=True)
class Group:
    """One `L-best3` item: a task's seeds group*s .. group*s+group-1, with what the pickers may
    see and, apart from it, the grades."""

    task: str
    s: int
    visible: list[Visible]
    patches: dict[int, str]  # by seed
    resolved: dict[int, bool]  # by seed; never shown to a picker
    base: dict[str, Any]


def groups(exp_dir: Path, rows: list[dict[str, Any]], group: int) -> list[Group]:
    """The complete groups of `rows` (done ledger rows of one arm and config hash). Groups with
    a missing seed or local check, or a task without its base check, are left out."""
    by_task: dict[str, dict[int, dict[str, Any]]] = defaultdict(dict)
    for r in rows:
        by_task[r["task"]][r["seed"]] = r
    out = []
    for task, seeds in sorted(by_task.items()):
        base_path = exp_dir / BASE_DIR / f"{task}.json"
        if not base_path.exists():
            continue
        base = json.loads(base_path.read_text())
        for s in range((max(seeds) + 1) // group):
            members = [seeds.get(group * s + i) for i in range(group)]
            dirs = [exp_dir / m["attempt_dir"] for m in members if m and m["attempt_dir"]]
            if len(dirs) < group or not all((d / LOCAL_CHECK).exists() for d in dirs):
                continue
            visible, patches, resolved = [], {}, {}
            for m, d in zip(members, dirs):
                seed = m["seed"]
                patches[seed] = (
                    (d / "patch.diff").read_text() if (d / "patch.diff").exists() else ""
                )
                check = json.loads((d / LOCAL_CHECK).read_text())
                tokens = m["executor_reasoning_tokens"] or 0
                visible.append(Visible(seed, not patches[seed].strip(), check, tokens))
                resolved[seed] = bool(m["resolved"])
            out.append(Group(task, s, visible, patches, resolved, base))
    return out


REFEREE_DIR = "diff-referee"  # runs/<experiment>/diff-referee/<task>-s<s>.json
_PICK_RE = re.compile(r"^\s*[*`]*PICK\s*:\s*([AB])\b[*`]*\s*$", re.IGNORECASE | re.MULTILINE)


def diff_referee_candidates(g: Group) -> list[Visible]:
    """Top usable, non-identical candidates tied on build status and broken visible tests,
    in a deterministic shuffled order (to prevent A/B position bias). Returns <2 when the
    fast local filter already settles the pick."""
    usable = [v for v in g.visible if v.usable() and not v.check["build_failed"]]
    if len(usable) < 2:
        return usable
    best_broken = min(v.broken(g.base) for v in usable)
    tied = [v for v in usable if v.broken(g.base) == best_broken]
    by_patch: dict[str, list[Visible]] = {}
    for v in tied:
        by_patch.setdefault(re.sub(r"\s+", "", g.patches[v.seed]), []).append(v)
    unique = [pick_local(same, g.base) for same in by_patch.values()]
    unique.sort(key=lambda v: v.seed)
    random.Random(f"referee/{g.task}/{g.s}").shuffle(unique)
    return unique[:2]


def build_referee_prompt(
    issue: str,
    patch_a: str,
    patch_b: str,
    cloud_probe: str | None = None,
) -> str:
    """Prompt for a local offline DiffReferee container (max 12 turns) comparing Patch A vs B."""
    probe_block = (
        f"\nSuggested discriminating test idea to verify locally:\n{cloud_probe.strip()}\n"
        if cloud_probe and cloud_probe.strip()
        else ""
    )
    return (
        "You are a local differential-test referee comparing two candidate patches for the issue below.\n"
        "Both patches are in `/tmp/patch_a.diff` and `/tmp/patch_b.diff` (and shown below).\n\n"
        f"<issue>\n{issue.strip()}\n</issue>\n\n"
        f"<patch_a>\n{patch_a.strip()}\n</patch_a>\n\n"
        f"<patch_b>\n{patch_b.strip()}\n</patch_b>\n"
        f"{probe_block}\n"
        "Instructions (budget: 24 turns max — stay fast and ALWAYS conclude with PICK: A or PICK: B):\n"
        "1. Read only the relevant code around where Patch A and Patch B differ semantically.\n"
        "2. Do NOT run the full slow test suite unless necessary; compile and run a tiny standalone\n"
        "   repro program (or single targeted test) on an input where Patch A and Patch B behave\n"
        "   differently (`git apply /tmp/patch_a.diff`, test, `git checkout -- .`, `git apply /tmp/patch_b.diff`, test).\n"
        "3. Do NOT write a new patch yourself. By turn 20 at the latest, decide which patch better\n"
        "   matches `<issue>` and end your final message with a single line:\n"
        "   `PICK: A` or `PICK: B`.\n"
    )


def build_tiebreaker_prompt(issue_summary: str, summary_a: str, summary_b: str) -> str:
    """Disagreement-only cloud tie-breaker prompt (~$0.005/call): asks only for one concrete
    discriminating input/test separating Patch A from Patch B (never called when patches agree)."""
    return (
        "Two candidate fixes for the issue below both pass existing tests, but differ.\n"
        "Do NOT pick a winner by guessing. Propose ONE concrete minimal input or edge-case test\n"
        "where Approach A and Approach B would produce different observable behaviour, and state\n"
        "what the correct output should be under the issue.\n\n"
        f"Issue:\n{issue_summary.strip()}\n\n"
        f"Approach A:\n{summary_a.strip()}\n\n"
        f"Approach B:\n{summary_b.strip()}\n"
    )


def parse_referee_pick(text: str) -> str | None:
    """Return 'A' or 'B' from the last `PICK: A|B` line in referee output, else None."""
    matches = _PICK_RE.findall(text or "")
    return matches[-1].upper() if matches else None


def compose(
    exp_dir: Path,
    rows: list[dict[str, Any]],
    group: int,
    reviews: dict[tuple[str, int], dict[str, Any]] | None = None,
    referees: dict[tuple[str, int], dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """One row per complete group (`groups`): each rule's pick scored by its grade, the oracle
    (any candidate resolves) and the mean (a random pick's expected score). With `reviews`
    (by (task, s): a record with `pick_seed` and `consulted`), the review consult's pick too;
    with `referees` (same shape), the local DiffReferee pick too."""
    out = []
    for g in groups(exp_dir, rows, group):
        if reviews is not None and (g.task, g.s) not in reviews:
            continue
        if referees is not None and (g.task, g.s) not in referees:
            continue
        row: dict[str, Any] = {
            "task": g.task,
            "seed": g.s,
            "candidates": "/".join(str(v.seed) for v in g.visible),
            "oracle": int(any(g.resolved.values())),
            "mean": sum(g.resolved.values()) / group,
        }
        for name, rule in RULES.items():
            picked = rule(g.visible, g.base)
            row[name] = int(g.resolved[picked.seed])
            row[f"{name} seed"] = picked.seed
        if reviews is not None:
            rec = reviews[(g.task, g.s)]
            row["review"] = int(g.resolved[rec["pick_seed"]])
            row["review seed"] = rec["pick_seed"]
            row["review consulted"] = int(rec["consulted"])
        if referees is not None:
            rec = referees[(g.task, g.s)]
            row["diff_referee"] = int(g.resolved[rec["pick_seed"]])
            row["diff_referee seed"] = rec["pick_seed"]
            row["diff_referee consulted"] = int(rec["consulted"])
        out.append(row)
    return out
