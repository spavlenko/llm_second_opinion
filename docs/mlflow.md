# MLflow in this project

How the experiments used MLflow 3.16, what the store holds, what its data shows, and what we
learned. The numbers come from the local store on 2026-10-18, through
`analysis/mlflow_summary.py` (read only; needs `scripts/mlflow-server.sh`).

## What we logged

- **Mandatory tracking.** `bench run` checks the server's `/health` first and does not start
  without it. `--no-mlflow` is only for tests and CI. So no experiment run is untracked.
- **One MLflow experiment per experiment file.** One parent run per arm, keyed by the config
  hash and reused when a batch resumes. It holds the pinned inputs as params, the git commit
  (every commit used, if a batch spans several), and summary metrics after every batch:
  resolve rate with its Wilson interval, exit reasons, tokens, cost.
- **One child run per item (task, seed, attempt).** About 45 metrics: resolved, turns, time,
  tokens per role, tool calls by tool, first edit and first test turn, consults, context size.
  The item directory goes in as artifacts (patch, pi log, advisor events, test logs).
- **One trace per item**, built after the run from the agent's own logs: a span per turn, per
  model call (messages, tokens) and per tool call, plus advisor spans per consult (brief,
  answer) and the grade. A trace has a median of 173 spans (sample of 40, `final-offline`).
- **Tags for honesty.** Items and arms of a `test` batch carry `lso.final=true`.

## What the store holds

| | Count |
|---|---|
| Experiments | 31 (from the toy smoke run on 2026-09-29 to the final run) |
| Arm runs | 97 |
| Item runs | 1,540 |
| Traces | 1,540 (one per item run) |
| Qwen item runs (no smoke, gold, replay or A4) | 1,266 |
| Qwen agent time | 108 hours |
| Size | 656 MB SQLite and 4.0 GB of artifacts |

MLflow keeps every attempt and every config hash. The ledger counts one attempt per
(task, seed) at the current hash. For example, MLflow holds 92 A0 item runs for
`holdout-offline`, and the ledger counts 80. The paired numbers below keep the counted hash and
the last attempt, and they match the ledger: final 22 vs 21 resolved, holdout 15 vs 23.

## What the data shows

### How Qwen works

- **Qwen uses the shell for almost everything.** Of 54,438 tool calls, 82.7% are `bash`, 9.5%
  `edit`, 4.7% `read`, 0.7% `write` and 2.4% `consult`. It reads files with `cat`, `sed` and
  `grep`, not with the read tool.
- **The prompt cache does most of the work.** 92.8% of the 1.64B executor prompt tokens were
  cached. Without the local server's prompt cache, agent turns would be much slower.
- **Most output is reasoning.** Reasoning is 72.2% of the 34.6M executor output tokens.
- **The context window is not the limit.** Only 33 of 1,266 runs compacted, and 75 went
  above 100k tokens (window 140k).
- **Most runs end by choice.** 1,118 finished, 138 hit the turn limit, 7 the time limit and
  3 crashed.

### Failed runs are longer, not shorter

A0 on the C++ tasks, 663 runs, medians:

| | Resolved (212) | Failed (451) |
|---|---|---|
| Turns | 27 | 36 |
| Time | 168 s | 196 s |
| First edit at turn | 10 | 13 |
| Peak context | 28k | 35k |
| Output tokens | 10.8k | 17.6k |

A failed run searches longer and thinks more, and then it stops with a wrong fix (91% of
failed runs end with "finished", lab notes 2026-10-09).

### What the advisor protocol costs in time

Paired A0 vs H-case-back, medians:

| | Final A0 | Final H | Holdout A0 | Holdout H |
|---|---|---|---|---|
| Turns | 36 | 50 | 37.5 | 54.5 |
| Time | 243 s | 437 s | 230 s | 370 s |
| First edit at turn | 13 | 16 | 13 | 17 |
| Peak context | 39k | 58k | 38k | 49k |
| Output tokens | 26.6k | 32.7k | 21.4k | 27.5k |
| First consult at turn | | 17 | | 15.5 |

- H runs take 1.6–1.8 times as long and about 14–17 more turns. The report, the
  experiment and the closing review all spend turns.
- The first edit comes 3–4 turns later: the report gate works as designed.
- This is why H stops at the turn limit twice as often (paper, section 4.3).

### Consult count and outcome

H runs by the number of consults (resolved / runs):

| Consults | 0 | 1 | 2 | 3 | 4 (the maximum) |
|---|---|---|---|---|---|
| Final | 0/1 | 0/1 | 2/13 | 17/31 | 2/17 |
| Holdout | 0/2 | 0/1 | 3/9 | 11/38 | 9/30 |

On the final run, runs that used all 4 consults resolved 2 of 17 (12%), and runs with 3
resolved 17 of 31 (55%). A fourth consult can come from the come-back prompt, which fires when
the executor goes 25 turns without a report. We did not check which prompt caused each fourth
consult. So this is a correlation, probably with hard runs, not an effect of the consult.

## How MLflow was used

MLflow had four jobs in the project:

1. **Record of every run.** Each of the 1,540 item runs carries its config hash, git commit and
   pinned inputs. Over many prompt iterations, any result can be traced to the exact code and
   prompts that made it.
2. **Run-by-run monitoring.** The arm runs update their summary metrics after every batch
   (resolve rate, exit reasons, tokens, cost), so a running experiment can be checked in the
   UI while it runs.
3. **Item inspection.** A trace shows one run turn by turn, with the advisor's brief and answer
   next to the model calls and tool calls, which is easier to read than the raw pi log.
4. **Views across experiments.** The summaries in this file come from one script over all 31
   experiments, with no new parsing code: how Qwen uses its tools, what the protocol costs in
   turns, how the consult count relates to the outcome.

Two findings started from MLflow queries (session logs, 2026-10-08 and 2026-10-10):

- **Agents used the internet.** The bash spans in the traces of the A4 runs (Kimi with full
  access) held network commands in 31 of 57 traces: 217 calls to the GitHub API (PRs,
  commits), raw upstream files, `git clone` and `git ls-remote`. A script over all logs then
  found the same in Qwen's runs (C++ A0: resolved 72% with a fetch, 25% without; lab notes
  2026-10-10). From then on, every main run was offline.
- **Build failures cluster by task.** A per-task table of the item runs showed tasks where
  almost every A0 run ended in `build_failed` (Catch2-2394 and Catch2-2849: 8 of 9). The logs
  showed why: the hidden tests call names that only the maintainers' fix adds. These became
  the interface tasks, labelled before the test run.

The same day's within-task comparison showed that no run metric separates resolved from failed
runs of one task (resolved runs used fewer turns in only 9 of 23 tasks). The across-task
medians above mostly reflect task difficulty.

MLflow also counts `tool_call_nudges`: the times Qwen wrote a tool call as text
(`<tool_call><function=bash>`), so that pi saw no call. We found this bug in the calibration
logs (4 of 62 runs had it, and 2 of them ended with an empty patch) and added a nudge that
asks Qwen to retry. Over the 1,266 Qwen item runs, 151 (12%) needed a nudge (255 nudges). They
resolved 38%, against 33% overall, so with the nudge such a run is not a lost run.

The mechanism analysis (advice uptake, consult replay, the hand labels of 502 answers and 27
discordant pairs) worked on the same data from the item directories and the ledger, which the
analysis scripts read directly.

Next step: log those analysis results back to MLflow as tags or evaluation results on the item
runs. Then the UI can filter, for example, "H wins where the advisor's check caught an error",
and the whole analysis lives next to the runs.

## Lessons

What worked:

- **Mandatory tracking with a health check.** No run went untracked.
- **Config hash as the key of the arm run.** Resumed batches go to the same run. Changed
  prompts or code make a new run, so results of different variants never mix.
- **Traces built after the run from the agent's logs.** They work for any agent and need no
  live instrumentation.
- **`log_batch` for metrics and params.** One call per item, not one per metric.

What did not work, or needs care:

- **MLflow keeps every attempt.** Counts and medians from MLflow need the counted config hash
  and the last attempt per (task, seed), or they disagree with the ledger.
- **`search_traces` accepts at most 500 results per page.** Page with the token.
- **Some metric names mislead.** `advice_applied` counts the advice injected into the
  executor's context, not advice the executor followed (uptake is in `bench uptake`).
- **The store grows.** 4.7 GB for 1,540 items, most of it artifacts that already exist in
  `runs/`. The store is not in the data archive ([data.md](data.md)); the archive has the
  ledgers and item directories, from which the results rebuild.
- **Port 5000 is taken** by macOS AirPlay, hence 5050.
- **Log noise.** MLflow 3.16 prints an agent hint on import; `MLFLOW_DISABLE_AGENT_HINT=1`
  silences it.

Not built:

- **Live OTel spans** from the plugin (roadmap). Traces after the run were enough.
- **`mlflow.genai.evaluate` scorers** and **MLflow Projects**: considered at the start; the
  harness keeps its own `bench report` and `bench score`, which work without a server.
