# A Second Opinion Without the Code: A Cloud Advisor for a Local Coding Agent

Draft, 2026-10-20; section 11, an addendum on Study 2, added 2026-12-12 from
[study2-results.md](study2-results.md). Every Study 1 number comes from [results-final.md](results-final.md), which
`analysis/results.py` generates from the run ledgers, or from
[results-followup.md](results-followup.md) (`analysis/followup.py`, exploratory analyses on the
same logs).

## Abstract

Some code must not leave the machine. A local open-weight model can work on it, but it is
weaker than cloud models. We ask whether a cloud model can help a local coding agent when the
cloud model never sees the source code. The executor, Qwen3.8 27B, runs locally in the pi
agent on offline C++ tasks from Multi-SWE-bench. The advisor, Kimi K3, gets only prose: the
issue, the executor's written reports and the latest build or test output. We tuned a
"case" protocol on development tasks: the executor investigates and reports before its first
edit, runs the experiment the advisor proposes, and files a closing report that the advisor
reviews. On 20 screened holdout tasks (80 pairs), the protocol raised the resolve rate from
19% to 29% (+10 pt, 95% CI +2..+19, McNemar p = 0.039). On the pre-registered test split
(63 unscreened tasks, one seed), it did not: 35% alone and 33% with the advisor (−2 pt,
CI −11..+10, p = 1.000). The advisor cost about $0.10 per task. Hand labels of 502 advisor
answers and 27 discordant pairs show both directions: an advisor check caught a real error in
7 of 15 wins for the advisor arm, and the advisor chose or endorsed the wrong design in 6 of 12
wins for the agent alone. The advisor's closing approval is a weak verifier: on the test
split, half of the approved runs failed, and the same approval also predicts the paired
agent-alone run. The gain on the holdout does not hold on unscreened tasks.

## 1. Introduction

Agents for coding send the repository to a cloud model. For proprietary or regulated code
this is not allowed. A local model avoids the problem, but local models resolve fewer tasks.

A middle way is a **second opinion**: the local agent does all the work and asks a stronger
cloud model for advice in words. The advisor sees what the agent tells it, not the files.
Anthropic's advisor tool uses the same pattern, but its advisor reads the full transcript.
PAPILLON and Minions split the work between a local and a cloud model, but not for agents that
edit a repository.

Our questions:

1. Does prose-only advice raise a local coding agent's resolve rate?
2. Through what mechanism does it help or hurt?
3. What does it cost?

Contributions:

- A harness that runs a local agent and a cloud advisor on offline, validated C++ tasks, and
  records every byte sent to the advisor ([spec.md](spec.md)).
- A case protocol for prose-only consults, tuned on development tasks.
- A pre-registered test with a null result, next to a positive result on screened tasks.
- Hand labels of every advisor answer and every discordant pair
  ([analysis/labels/](../analysis/labels/)).

## 2. Related work

See [related-work.md](related-work.md). In short:

- **Advisor tool** (Anthropic): the executor consults a stronger model mid-task. The advisor
  sees the full transcript. Gains shrink as the executor gets closer to the advisor.
- **PAPILLON**: a local model writes the query for a remote model, and prompts are tuned
  against quality minus leakage.
- **Minions**: the cloud model plans, and the local model reads the data.
- **Re-identification and memorisation**: models re-identify text from context, and
  SWE-bench-style repositories are memorised. Removing code does not remove all exposure.

## 3. Setup

### 3.1 Agents and models

- **Executor:** Qwen3.8 27B on the user's own machine, temperature 0.6, reasoning effort
  medium. It runs in pi 0.99.1 inside a Docker container per task.
- **Advisor:** Kimi K3 through its API, reasoning effort high.
- **Budget:** 80 turns and 40 minutes per run, the same for both arms. Consults spend turns.
- **Offline:** task containers have no internet. In earlier online runs, agents fetched the
  upstream fixes, so we report only offline runs.

### 3.2 Arms

- **A0:** the executor alone.
- **H (H-case-back):** the executor with a `consult` tool and the case protocol.

### 3.3 What the advisor sees

The consult brief carries three things only:

1. the executor's report, written in prose (target about 150 words per field)
2. the issue text
3. the latest failed build or test output

It carries no source files, diffs, executor reasoning or edits. The advisor answers in about
300 words, with at most 15 lines of code (an acceptance check). Answers stay in the advisor's
memory for later consults in the same run.

Build and test output can quote source lines (a compiler error quotes the line it rejects).
So "no source code" means no files or diffs, not zero code tokens. An audit of all 502 briefs
against the repositories at the base commit measures this. 11% of briefs hold at least one
verbatim source line of 25 or more characters, at most 5 per brief, and about 1.3% of the text
the executor wrote is in 40-character windows of the source. These are upper bounds (some
matches are file names or test summaries). The code that reaches the advisor is single
statements and declarations in the report, not blocks or files.

### 3.4 The case protocol

We tuned the protocol in six iterations on 5 development tasks × 2 seeds (spec Decision log,
2026-10-09). Each iteration fixed a loss we saw in the transcripts:

1. **Report gate:** edits are refused until the executor files an investigation report.
   The advisor answers with 2–3 candidate causes, an experiment and a prediction for each,
   and acceptance criteria.
2. **Closing report:** when the executor stops after edits, it reports what it changed and
   the test results. The advisor reviews them.
3. **Tests that encode the bug:** the executor may leave such a test failing and report it.
4. **Uptake:** the executor runs an experiment before it edits, and it may set advice aside
   only by citing a command's output. "Recall is not evidence."
5. (Not kept: acceptance checks written from user code.)
6. **Come back:** after 25 turns without a report, the executor is asked to report. Before it
   approves a closing report, the advisor names the strongest reason the maintainers would
   reject the change and checks it.

At most 4 consults per run.

### 3.5 Tasks and grading

- **C++ tasks:** 123 Multi-SWE-bench C++ instances (nlohmann/json, fmt, simdjson, Catch2),
  built for arm64 and validated with the gold patch. Split into 60 `dev` and 63 `test` tasks.
- **Grading:** the upstream fail-to-pass and pass-to-pass tests, run offline. The gold patch
  passes on all 63 test tasks.
- **Interface tasks:** tasks whose hidden tests need a name that only the upstream fix brings
  in. We labelled them before the runs (17 of 63 test tasks, 8 of 20 holdout tasks). On these
  tasks an agent passes only by naming things as the maintainers did, or by recall.
- **Holdout:** 20 `dev` tasks not used for tuning, screened as signal tasks: A0 resolved at
  most 1/3 of runs and A4 (Kimi as the agent, with full access) at least 2/3. Four seeds.
- **Test:** all 63 `test` tasks, unscreened. Pre-registered on 2026-10-11 with McNemar on all
  pairs as the main test.

### 3.6 Statistics

Pairs are (task, seed). We report the resolved-rate difference with a paired bootstrap CI over
tasks (10,000 resamples) and an exact two-sided McNemar test on the discordant pairs.

## 4. Results

### 4.1 Confirmatory: the test split

| Comparison | Pairs | A0 | H | Diff (pt) | 95% CI | H-only / A0-only | McNemar p |
|---|---|---|---|---|---|---|---|
| All tasks (main test) | 63 | 22/63 (35%) | 21/63 (33%) | −2 | −11..+10 | 5 / 6 | 1.000 |
| Logic tasks | 46 | 21/46 (46%) | 20/46 (43%) | −2 | −15..+11 | 4 / 5 | 1.000 |
| Interface tasks | 17 | 1/17 (6%) | 1/17 (6%) | +0 | −18..+18 | 1 / 1 | 1.000 |

The advisor did not raise the resolve rate on unscreened tasks. The CI excludes gains above
10 pt.

### 4.2 Exploratory: holdout and follow-ups

| Comparison | Pairs | A0 | H | Diff (pt) | 95% CI | H-only / A0-only | McNemar p |
|---|---|---|---|---|---|---|---|
| Holdout: all | 80 | 15/80 (19%) | 23/80 (29%) | +10 | +2..+19 | 10 / 2 | 0.039 |
| Holdout: logic | 48 | 14/48 (29%) | 22/48 (46%) | +17 | +6..+27 | 9 / 1 | 0.021 |
| Holdout: interface | 32 | 1/32 (3%) | 1/32 (3%) | +0 | −9..+9 | 1 / 1 | 1.000 |
| Holdout, 120 turns | 18 | 3/18 (17%) | 5/18 (28%) | +11 | +0..+35 | 2 / 0 | 0.500 |
| Interface given | 16 | 11/16 (69%) | 12/16 (75%) | +6 | −12..+25 | 2 / 1 | 1.000 |
| Live-smoke (Python) | 20 | 4/20 (20%) | 0/20 (0%) | −20 | −50..+0 | 0 / 4 | 0.125 |

![Paired differences](figures/paired-diff.svg)

- **Holdout:** a clear gain, all of it on logic tasks.
- **120 turns:** the pairs that stopped at 80 turns, rerun with 120. The gain stays, so the
  turn budget does not explain it.
- **Interface given:** the executor gets the declarations the hidden tests use (the advisor
  does not). Both arms then resolve most tasks, and the advisor adds little. The interface
  tasks fail on naming, not on the fix.
- **Live-smoke:** 10 recent Python tasks from SWE-bench-Live. The advisor arm lost all 4
  discordant pairs. The prompts were shaped for C++.

### 4.3 How runs end

| Run | Arm | Finished | Turn limit | Build failed |
|---|---|---|---|---|
| Test | A0 | 53 | 10 | 23/63 |
| Test | H | 43 | 20 | 23/63 |
| Holdout | A0 | 74 | 6 | 37/80 |
| Holdout | H | 66 | 13 (+1 crash) | 33/80 |

The advisor arm stops at the turn limit about twice as often. The protocol spends turns on
reports and experiments.

### 4.4 Single-arm runs

- **facts-dev:** A0 resolves 40/80 (50%) on the other 40 `dev` tasks. The H arms were not run.
- **AtCoder pilot:** A0 resolves 20/22 (91%) of AtCoder ABC D–G problems, graded on the sample
  tests only. This is an upper bound and leaves no room for an advisor to help.

## 5. Mechanism

One coder (not blind) labelled every advisor answer in the H runs of the test, holdout and
live-smoke sets.

| Label | Consults |
|---|---|
| Confirm | 312 |
| Check (evidence gap, extra test, "not done") | 125 |
| Change of plan from the advisor's prior or the issue | 46 |
| Change of plan from upstream recall | 13 |
| Change of plan from the executor's local evidence | 5 |
| Empty answer | 1 |
| Total | 502 |

Most answers (62%) only confirm. Per item, by the strongest advisor action, against the
paired A0 run:

| Item type | Items | A0 | H | H-only | A0-only |
|---|---|---|---|---|---|
| Advisor checked, plan unchanged | 63 | 22 | 26 | 10 | 6 |
| Advisor only confirmed | 50 | 14 | 10 | 1 | 5 |
| Advisor changed the plan (prior or recall) | 42 | 5 | 7 | 3 | 1 |
| Plan changed from local evidence only | 4 | 0 | 1 | 1 | 0 |

The 27 discordant pairs, by mechanism:

| Winner | Mechanism | Pairs |
|---|---|---|
| A0 | advisor chose or endorsed the wrong design | 6 |
| A0 | interface or name miss | 3 |
| A0 | executor recall overturned correct advice | 1 |
| A0 | single_include omission | 1 |
| A0 | noise | 1 |
| H | advisor check caught a real error | 7 |
| H | A0 build failure or omission | 3 |
| H | advisor recalled upstream wording | 2 |
| H | advisor confirmed executor design | 1 |
| H | executor alone against advice | 1 |
| H | noise | 1 |

![Discordant pairs by mechanism](figures/discordant-mechanisms.svg)

Our reading:

- **Checks help.** When the advisor asks for evidence or an extra test, the executor finds
  real errors.
- **Endorsement hurts.** Without the code, the advisor judges the design from the executor's
  report. When the report describes a wrong design well, the advisor approves it, and the
  executor stops with more confidence.
- **Confirmations are not neutral.** On items where the advisor only confirmed, A0 won 5 of 6
  discordant pairs.

The two effects nearly cancel on unscreened tasks. On the screened holdout, where A0 often
fails, checks had more errors to catch.

### 5.1 The closing verdict as a verifier (exploratory)

We labelled the advisor's last answer in each H run: approve ("Done", also "Done if a named
check passes"), reject ("Not done"), or no closing review (the run ended before it). A rule
labelled 54 answers and the same coder labelled 109 by hand.

| Run | Approved: H resolved | Not approved: H resolved | Failed H runs approved | Approved: paired A0 resolved | Not approved: paired A0 resolved |
|---|---|---|---|---|---|
| Test | 14/28 (50%) | 7/35 (20%) | 14/42 (33%) | 13/28 (46%) | 9/35 (26%) |
| Holdout | 17/53 (32%) | 6/27 (22%) | 36/57 (63%) | 11/53 (21%) | 4/27 (15%) |

- On the test split an approved run resolves more often than a run without approval (Fisher
  p = 0.016). But half of the approved runs fail.
- The approval also predicts the **paired A0 run**, which the advisor never saw (46% vs 26%).
  So the approval mostly tracks how hard the task is, not whether this patch is right. This
  agrees with section 5: a blind reviewer judges the report.
- **Without the interface tasks** the pattern holds. On the 46 logic tasks of the test split,
  approved runs resolve 14/21 (67%) and the others 6/25 (24%), and the paired A0 runs split
  almost as much (62% vs 32%). Half of the wrong approvals on the test split (7 of 14) are on
  interface tasks, where all 7 approved patches failed: the advisor cannot see that the hidden
  tests need other names. On the 12 holdout logic tasks the approval does not separate at all
  (44% vs 50%), and the advisor approved 20 of the 26 failed runs.
- **A picker** that keeps H's patch when the advisor approved it, and A0's patch otherwise,
  resolves 23/63 (37%) on the test split (A0 35%, H 33%) and 21/80 (26%) on the holdout
  (H 29%). It does not help.
- **The arms fail on different tasks.** On the test split, A0 or H resolves 27 of 63 tasks
  (43%), 5 more than A0 alone. The advisor's verdict cannot find these 5. A verifier with
  access to the code could.

## 6. Cost

| Run | H items | Kimi tokens | Per item | USD | USD per item |
|---|---|---|---|---|---|
| Test | 63 | 0.79M | 12.5k | $6.25 | $0.099 |
| Holdout | 80 | 1.06M | 13.3k | $7.94 | $0.099 |
| Holdout, 120 turns | 18 | 0.25M | 14.0k | $2.00 | $0.111 |
| Interface given | 16 | 0.23M | 14.5k | $1.74 | $0.109 |
| Live-smoke | 20 | 0.27M | 13.6k | $2.02 | $0.101 |

At the Kimi K3 list price ($5 / $15 per 1M input / output tokens, cached input billed as
input), a task costs about $0.10 of advice. The executor is local. For comparison, Kimi as the
full agent (A4) used about 0.33M tokens per item on the Python tasks, about 25 times more.

## 7. Deviations from the pre-registration

- **Seed 1 was not run.** Access to the executor model ended on 2026-10-14. The main test uses
  the 63 pairs of seed 0, not the pre-registered 126.
- **Seed 0 was read early** (2026-10-11), before seed 1 was due, at the author's request.
  Nothing in the arms changed after that read.
- **The hard/easy subset analysis was not done.** It needed seed 1.

## 8. Limitations

- One executor and one advisor. A weaker executor may gain more.
- Small samples: the test CI is about ±10 pt.
- The holdout was screened with A4, which favours H. The holdout result is exploratory.
- One coder made all labels, and the coder was not blind to the arm.
- No full-context advisor arm on the test split, so we cannot give the price of privacy as a
  resolve-rate difference. A4 was too expensive.
- Exposure is lower but not zero: the issue, code fragments in the reports (section 3.3) and
  the build output go to the advisor, and the repositories are public and likely memorised.
  We did not run a re-identification probe on the briefs.
- Multi-SWE-bench tasks are likely in both models' training data.

## 9. Future work

- **New code, not bug fixes.** The advisor may help more when the executor writes new code.
  Our data does not support this yet (interface given: 11 vs 12 of 16; AtCoder at the ceiling).
  An AtCoder test with hidden tests would check it.
- **A second rater** for the discordant pairs.
- **Re-identification probe:** can the advisor name the file or function from the brief?
- **Less endorsement:** an advisor that asks for evidence before it confirms a design.
- **Other model pairs**, and a full-context arm to give the price of privacy.

## 10. Reproducibility

- Code, prompts, configs and manifests: this repository. Each run records its config hash.
- Results: `python analysis/results.py` rebuilds [results-final.md](results-final.md) and the
  figures from the run ledgers and the hand labels. `python analysis/followup.py` rebuilds
  [results-followup.md](results-followup.md). `analysis/exposure.py` (needs the task images)
  rebuilds its input `analysis/exposure.csv`.
- Run data: [data.md](data.md) describes the archive (ledgers, patches, grades, transcripts)
  and how to rebuild the results from it with `LSO_RUNS`.

## 11. Addendum: Study 2 (December 2026)

Study 2 took up four items of section 9 with a new cohort, not pooled with the runs above.
Details and the per-item checks are in [study2-results.md](study2-results.md).

- **Less endorsement.** A new policy, H-check, consults only on a trigger (a reasoning stall,
  a burst of failed commands, failed tests after an edit). The advisor is told never to confirm
  and never to choose a design without local precedent; a local finish gate replaces the
  closing review. The advisor is GLM-5.3 through OpenRouter. A control arm, H-self, runs the
  same protocol with the executor as its own critic.
- **New tasks.** Terminal-Bench 2 Verified, rebuilt to run offline: 18 `dev` and 24 `test`
  tasks. Post-cutoff Python repositories (SWE-rebench, January to March 2026) and recent
  SWE-bench Pro Ansible tasks were also built, but Qwen 27B alone solved 10 of 13 and 13 of 14
  of their `dev` tasks, which left too little room to measure help.
- **Pre-registered result.** On the 24 `test` tasks with 2 seeds, A0 resolved 30 of 48, H-self
  27 and H-check 26. H-check against A0: −8.3 pt, 95% CI −20.8..+6.2, McNemar p = 0.34;
  against H-self: −2.1 pt, p = 1.0. The `dev` pilot had shown 8, 9 and 11 of 18. As in Study 1,
  the `dev` gain did not hold on `test`. A plugin bug told the advisor that no files had been
  edited in 28 of 35 `test` briefs. On the 15 items where every brief had it, H-check and A0
  both resolved 4, so the bug does not account for the result.
- **Rerun with the bug fixed (added 2026-12-19).** Pre-registered before the run: H-check
  again on the same 48 items with the fixed plugin, against the same A0. It resolved 28 of 48
  (+4 / −6, McNemar p = 0.75, 95% CI −14.6..+6.2 pt), and 5 of 18 on the hard tasks against
  A0's 8. The matching H-self rerun was stopped at 31 of 48 items and isn't reported.
- **A weaker executor.** Nemotron 3.5 Lightning 30B-A3B (3B active) on the 20 Python `dev`
  tasks: A0 5, H-self 4, H-check 3. The advisor won no task the executor lost alone. This is
  `dev` data with one seed.
- **Re-identification.** On 12 C++ `dev` tasks, the issue text alone lets the advisor name the
  repository 86–100% of the time; the scrubbed briefs raised file top-1 from 0.43 to 0.71
  (n = 7). No Study 2 brief held verbatim source code.
- **A local referee (exploratory).** On the 63 Study 1 `test` pairs, the local Qwen 27B built
  and tested both patches and picked one: 25 resolved against 22 for A0 and 21 for H-case-back,
  right on 9 of the 11 pairs where exactly one patch resolved (+4 / −1 against A0, p = 0.38).
  It draws on two rollouts per task. The same referee over two plain runs of A0 scored 23/61
  against 25/61 with H-case-back as the second patch (+2 / −4, p = 0.69), so the gain comes
  from having a second attempt and can't be credited to the advisor.

Taken together, a code-free advisor consulted mid-run did not beat the executor alone on
either pre-registered `test` split, with two advisors (Kimi K3 in Study 1, GLM-5.3 in Study
2), two policies and two task families. Kimi K3.1 ran H-check only in a 12-task `dev` pilot
(6 of 12). Section 8's limits on sample size still apply: the Study 2 `test` CI is about
±14 pt, and only Qwen 27B ran on `test`.
