# Study 2 results: a check-only advisor, and a local referee

Date: 2026-12-12 (corrected the same day; see "Corrections" at the end).

Hardware: a Mac Studio (M5 Ultra, 256 GB) serves the local models through TensorFold 1.4.1;
the harness and Docker run on the laptop, with every task container offline (`--network=none`,
only the local metering proxy reachable).

Models:

- Executor: Qwen3.8 27B (TensorFold MLX 4-bit, DFlash2, 160k context), the same model as in
  Study 1.
- Small executor (H2 only): NVIDIA Nemotron 3.5 Lightning 30B-A3B (MLX 4-bit, 3B active
  parameters, 485 tok/s, 97% prompt-cache hits).
- Cloud advisor: GLM-5.3 through OpenRouter ($0.07 in, $1.40 out per million tokens). Kimi
  K3.1 Pro ($0.25 / $8.10) ran in one 12-task `dev` pilot only.

## Summary

Study 2 changed the help policy (H-check: consult on a trigger, the advisor only tries to
falsify, no confirmations, no design choices without local precedent), the advisor (GLM-5.3),
and the tasks (Terminal-Bench 2 and post-cutoff Python). It added H-self, the same protocol
with the local model as its own critic, to separate the protocol's effect from the cloud
model's.

1. On the pre-registered Terminal-Bench 2 `test` split, H-check did not beat the executor
   alone (26/48 against 30/48, p = 0.34) nor the local self-critic (26/48 against 27/48,
   p = 1.0). All three arms tie on the medium tasks (22/30); the differences are on the hard
   ones, and none is significant. A pre-registered rerun of H-check with the telemetry bug
   fixed (section 1.1) scored 28/48 against the same 30/48 (p = 0.75): still no gain.
2. With a much weaker executor (Nemotron, 3B active) on post-cutoff Python `dev` tasks, the
   order was the same: A0 5/20, H-self 4/20, H-check 3/20. Small and `dev` only.
3. A local referee that picks between two patches already on disk (DiffReferee v2) chose the
   better patch in 9 of 11 pairs where exactly one was right, and resolved 25/63 on Study 1's
   `test` run against 22/63 for A0. That is +4.8 pt but not significant (+4/−1 against A0,
   p = 0.38, 95% CI −1.6..+12.7). Its fair baseline is the same referee over two plain A0
   runs. That scored 23/61 against 25/61 with the advisor's run as the second patch (+2/−4,
   p = 0.69, CI −11.5..+4.9). The two are within noise of each other, so the referee's small
   gain can't be credited to the advisor.
4. No brief carried verbatim source code (0 of 65 briefs), but on well-known C++ repositories
   the scrubbed prose still helped the advisor name the file (top-1 0.43 → 0.71, n = 7).

Across Study 1 (Kimi K3, C++) and Study 2 (GLM-5.3, Terminal-Bench 2), a code-free advisor
consulted mid-run did not beat the executor alone on any pre-registered `test` split. Kimi
K3.1 with the H-check policy was only run in the 12-task `dev` pilot, so Study 2 does not
show that the result holds for every advisor.

## 1. Pre-registered result: Terminal-Bench 2 (`tb2-final`)

The `test` split of `tasks/manifests/tb2-verified-v2.yaml` is 24 tasks never used for tuning
(9 hard, 15 medium), run with 2 seeds: 48 paired items per arm, 144 items in all, no errors,
fully offline. The configs were locked on 2026-12-07 and match the `tb2-dev` pilot: 45 minutes
and 100 turns, 120k context and 110k output, `no_edit_stall_turns` 25, at most 6 consults,
`max_answer_tokens` 16000, no local finish gate.

| Arm | All (48) | Hard (18) | Medium (30) | Either seed (24 tasks) | Mean time | Consulted | Advisor output tokens | Cloud cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A0 (Qwen alone) | 30 (62.5%) | 8 | 22 | 17 (70.8%) | 914 s | — | — | $0 |
| H-self (Qwen as its own critic) | 27 (56.2%) | 5 | 22 | 15 (62.5%) | 1,103 s | 20/48 | 316,844 | $0 |
| H-check (GLM-5.3, L1) | 26 (54.2%) | 4 | 22 | 15 (62.5%) | 961 s | 21/48 | 44,089 | $0.066 |

Paired comparisons (task-clustered bootstrap with 10,000 resamples, exact McNemar):

- H-check against A0: −8.3 pt, 95% CI −20.8..+6.2, p = 0.34 (+3 / −7). Among the 21 consulted
  items, 6 against 8 (+1 / −3).
- H-check against H-self: −2.1 pt, CI −10.4..+4.2, p = 1.0 (+2 / −3).
- H-self against A0: −6.2 pt, CI −16.7..+6.2, p = 0.45 (+2 / −5).

Running A0 twice and keeping either success gives 17/24 tasks, more than an oracle choosing
between A0 and H-check on the same seed (33/48).

The `tb2-dev` pilot (18 tasks, 1 seed) had pointed the other way: A0 8/18, H-self 9/18,
H-check 11/18, with hard tasks 0/8 → 4/8. That gain did not hold on `test`, as in Study 1.

**The telemetry bug.** On Terminal-Bench containers, which are not git repositories, the plugin
measured edits from git, so a brief could say "Diff footprint: 0 file(s) edited", "NO_EDITS"
and "Repro Red->Green: NO" when the executor had in fact edited files through `bash`. Counted
in `advice.jsonl`, 28 of the 35 H-check briefs in `tb2-final` carried that text, and so did 10
of 13 in the `tb2-dev` pilot (some early-turn briefs may be true, since no edit had been made
yet). The bug was fixed after the run. It does not explain the null result:

- The 15 items whose every brief carried the text: H-check 4, A0 4.
- The 4 items whose briefs were all correct: H-check 2, A0 4. The two losses,
  `write-compressor` s0 and `custom-memory-heap-crash` s0, had correct telemetry
  ("Red->Green: YES", 1 file edited), so the bug did not cause them.
- The `tb2-dev` pilot that looked positive ran with the same bug.

Of the three consulted losses first blamed on the bug, only `chess-best-move` s1 was exposed
to it. The rerun with the fix is in section 1.1.

### 1.1 Rerun with the telemetry fix (`tb2-final-v2`, 2026-12-13)

Pre-registered in the spec decision log before the run: H-check rerun on the same 24 `test`
tasks and 2 seeds with the fixed plugin, nothing else changed (`experiments/tb2-final-v2.yaml`).
A0 never sees a brief, so its `tb2-final` run (30/48) is reused.

| Arm | All (48) | Hard (18) | Medium (30) | Advisor output tokens | Cloud cost |
|---|---:|---:|---:|---:|---:|
| A0 (from `tb2-final`) | 30 (62.5%) | 8 | 22 | — | $0 |
| H-check v1 (bug) | 26 (54.2%) | 4 | 22 | 44,089 | $0.066 |
| H-check v2 (fixed) | 28 (58.3%) | 5 | 23 | 57,558 | $0.085 |

- H-check v2 against A0 (primary): +4 / −6, McNemar p = 0.75, task-clustered bootstrap 95% CI
  −14.6..+6.2 pt. Hard tasks +1 / −4 (p = 0.38).
- H-check v2 against v1: +5 / −3, p = 0.73. Fixing the telemetry moved little.
- The fix works: 39 briefs over 24 consulted items. 23 say "0 files edited", and all 23 are
  true at that point; the other 16 report 1–8 files.
- One crash (`extract-moves-from-video` s1) was a context overflow in `pi`, not the advisor;
  every arm scores 0 on that task.
- H-self v2, the secondary comparison, was paused for the Study 3 gate and stopped at 31 of 48
  items (17 resolved). It isn't reported as a result.

## 2. Small executor on post-cutoff Python (`py2026-nemotron-dev`)

The `dev` split of `tasks/manifests/rebench-2026-py-v2.yaml`: 20 Python repositories from
January to March 2026, after the models' training cutoff, with the repository's own tests and
the local finish gate on. The 25 `test` tasks were not touched. 60 items, no errors, all bug
fixes in place (these are git repositories, so the telemetry bug did not apply).

| Arm | Resolved (20) | Mean time / turns | Consulted | Advisor output tokens | Cloud cost | Against A0 |
|---|---:|---:|---:|---:|---:|---:|
| A0 (Nemotron alone) | 5 (25%) | 166 s / 66.8 | — | — | $0 | — |
| H-self | 4 (20%) | 235 s / 70.9 | 11/20 | 66,417 | $0 | +0 / −1 |
| H-check (GLM-5.3, L1) | 3 (15%) | 265 s / 71.0 | 15/20 | 10,664 | $0.016 | +0 / −2 |

With room to improve (A0 at 25%), the advisor still won no task the executor lost alone. This
argues against the idea that a weaker executor gains more from the advisor (H2), but 20 `dev`
tasks and one seed are only an indication.

## 3. Local referee: DiffReferee v2 on Study 1's `test` run

`bench referee` gives the local Qwen 27B both patches of each Study 1 `final-offline` pair (A0
and H-case-back, 63 tasks, seed 0), lets it build and run the visible tests in a container for
up to 24 turns, and asks it to pick one. It never sees the hidden tests. Version 2 adds a
forced final verdict, without tools, when the turn limit comes before a `PICK:` line.
Per-pair records are in `runs/final-offline/diff-referee/A0-vs-H-case-back/`.

| Selector | Resolved (63) | Against A0 | Right on the 11 split pairs | Cloud cost | Code sent |
|---|---:|---:|---:|---:|---:|
| A0 alone | 22 (34.9%) | — | 6 | $0 | none |
| H-case-back (Study 1, Kimi K3) | 21 (33.3%) | −1.6 pt | 5 | about $6 | L1 prose |
| Random choice (expected) | 21.5 | −0.8 pt | 5.5 | $0 | none |
| LocalFilter (visible tests only) | 21 (33.3%) | −1.6 pt | 5 | $0 | none |
| DiffReferee v2 | 25 (39.7%) | +4.8 pt | 9 | $0 | none |
| Oracle (A0 or H) | 27 (42.9%) | +7.9 pt | 11 | — | — |

Of the 63 pairs, 50 went to the referee and 25 of those needed the forced verdict. 11 were
settled by the local check without it (a patch was empty or did not build, one broke more
visible tests, or the two patches were the same), and 2 (`simdjson-1615`, `simdjson-2016`)
were skipped because their task image was missing on the laptop, and defaulted to A0. In both
skipped pairs neither patch resolved the task, so the score is unaffected. Against A0 the referee
is +4 / −1 (McNemar p = 0.38, bootstrap 95% CI −1.6..+12.7 pt). Version 1, without the forced
verdict, resolved 24/63; its table is kept as `runs/final-offline/diff-referee-v1.csv`.

The referee chooses from two rollouts per task, so some of the gain may come from having two
attempts at all rather than from the advisor's run. The best-of-two baseline below tests that.

### 3.1 Best-of-two baseline (2026-12-13)

`experiments/final-offline-a0b.yaml` ran A0 once more (arm `A0b`) on the 61 `test` tasks
that have an image, on the Mac Studio, and `bench referee --experiment-b` then picked
between October's A0 and `A0b` with the same referee. The analysis was fixed in the spec
decision log before the run. The two skipped `simdjson` tasks were unresolved by every arm,
so the A0-vs-H numbers on 61 tasks match the 63-task table above. Per-pair records are in
`runs/final-offline/diff-referee/A0-vs-A0b/`, and the table is in
`runs/final-offline/diff-referee-a0b.csv`.

| On the same 61 tasks | Resolved | Split pairs | Referee right on them |
|---|---:|---:|---:|
| A0 (October) | 22 | — | — |
| A0b (new run) | 21 | — | — |
| H-case-back | 21 | — | — |
| Oracle (A0 or A0b) | 25 | 7 | — |
| Oracle (A0 or H) | 27 | 11 | — |
| DiffReferee(A0, A0b) | 23 | 7 | 5 |
| DiffReferee(A0, H-case-back) | 25 | 11 | 9 |

- DiffReferee(A0, A0b) against DiffReferee(A0, H): 23 against 25, +2/−4, McNemar p = 0.69,
  bootstrap 95% CI −11.5..+4.9 pt. Within noise.
- DiffReferee(A0, A0b) against A0: +2/−1, p = 1.0, CI −3.3..+8.2 pt.
- The referee looked at 46 pairs, 24 of them with a forced verdict. One pair
  (`nlohmann__json-2963`) ended with no pick and defaulted to A0; both patches were right
  there, so the score is unaffected.

Reading. The advisor's run was a slightly more useful second patch than a plain second A0 run:
the two runs disagree on 11 tasks against 7, and the oracle is 27 against 25. But the
difference between the two referees is 2 tasks out of 61, with a CI that runs from −11.5 to
+4.9 pt. That is too small to credit the advisor. The referee itself picks well when the two
patches differ (14 of 18 split pairs across both baselines), but at about 1 in 6 tasks with a
split, that adds 1 to 3 tasks over A0.

Caveat. A0b ran on the Studio with a 75-minute wall limit, against October's 40 minutes on
the earlier server, and it hit the turn limit more often (15 of 61 against 10 of 63). It
resolved about the same number of tasks (21 against 22), so this is not a stronger run.

## 4. Exposure

`bench exposure` found no verbatim source span, fenced code block, or code line in the advice
in any of the 65 H-check briefs across `tb2-dev`, `tb2-final` and `py2026-nemotron-dev`; no
role-map leaks; and the re-identification probe could not name the Terminal-Bench task's
repository (top-1 0.0, n = 21; these tasks are not well-known repositories). On the 12 C++
`dev` tasks of the advisor pilot (`shootout-v2`), the issue text alone already lets GLM-5.3
name the repository 86–100% of the time, and the scrubbed prose raised file top-1 from 0.43
to 0.71 and function top-1 from 0.50 to 0.83 (n = 7 and 6). Removing code does not stop a
cloud model from locating well-known code.

## 5. Engineering findings

Fixed on the `data-fixes` branch:

1. **Edit telemetry on non-git workspaces.** Described in section 1. The plugin now snapshots
   the workspace on disk and uses shell verification (`LSO_GRADE_IN_PLACE`) when there is no
   git (`plugin/advisor-core`, `plugin/pi-binding`, `harness/.../adapters/pi.py`).
2. **TensorFold thinking dump.** On 2 of 48 items in every `tb2-final` arm (6 of 144), the
   server ended a 128k–258k-character thinking block mid-sentence with `finish_reason: stop`
   and no tool call, and pi exited on turn 2. Each arm lost the same number of items this way,
   so the comparison is not biased. Fixed in `agents/pi/toolcall-nudge.ts` and
   `plugin/pi-binding/src/index.ts`.
3. **Errors inside streamed responses.** An error chunk inside an HTTP 200 stream raised
   "HTTP 200 without usage" and discarded completed runs. Fixed in `metering.py`.
4. **Benchmark hygiene.** Parametrized pytest IDs containing spaces are truncated in the
   `ScaleAI/SWE-bench_Pro` and `nebius/SWE-rebench-leaderboard` test lists (fixed with
   `_resolve_truncated()` in `validate.py`); `--hygiene` caught visible tests that fail on the
   gold patch; and `extract-moves-from-video` cannot be solved offline (it needs a YouTube
   video). On that task the executor asked the advisor for the moves verbatim, and the advisor
   suggested probing the local metering proxy and searching the file system for the grader.
   The offline network and copying `/tests` in only after the agent exits contained both.
   The task is in the `test` split and fails in every arm.

## Conclusion

On these tasks, short prose advice from a cloud model that cannot see the code did not help
a local executor mid-run, in either study, with either executor. The advisor's own
answers are often right (the Mechanism section of `docs/results-final.md`, and the `tb2-dev`
mechanism notes in `docs/lab-notes.md`), but the gains and losses cancel. The most promising lead is local and
post-hoc: run more than one local attempt and let a local referee that can build and test
choose. Against two plain local attempts it scored 23/61 against 25/61 with the advisor's run
(p = 0.69), so the small gain belongs to the referee and to having a second attempt, not to the
advisor.

## Corrections (2026-12-12)

The first version of this file said:

- "0 fallbacks" for DiffReferee v2. Two pairs were skipped for a missing task image and
  defaulted to A0; neither patch resolved in either.
- That DiffReferee "cleanly beat" A0. It is +4.8 pt, not significant, and lacks a best-of-two
  baseline.
- That the result held "regardless of cloud advisor (Kimi vs GLM)". Kimi K3.1 ran H-check in
  the 12-task `dev` pilot only (6/12, against a 4-run A0 mean of 44% on those tasks).
- That the telemetry bug was in 33/33 briefs and caused the three consulted timeout losses.
  It was in 28 of 35 briefs, and only one of those three losses was exposed to it.

`runs/final-offline/diff-referee.csv` held the version 1 numbers (24/63); it was regenerated
from the version 2 per-pair records.
