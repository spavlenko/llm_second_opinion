# Roadmap

The build order from [spec.md](spec.md), at several days a week (~8 weeks to the pilot, ~11 to
confirmed results). Each step ends with something that runs. Tick items as they land and note
anything deferred.

Step 2 carries the most risk: arm64 build problems only show up during validation.

## Week 1 — skeleton, contracts, mock server

- [x] Monorepo skeleton, README, MIT license
- [x] Contract models (`contracts.py`) and generated JSON Schemas in `schemas/`, with a drift test
- [x] Experiment config: YAML + env interpolation, sweeps, validation, config hash, `run_config()`
- [x] Mock model server with replay, streaming, and upstream recording (`bench mock-server`)
- [x] Node 26 + pnpm 12 toolchain; MLflow 3.16 installed, local server script (`scripts/mlflow-server.sh`)
- [x] Generated TypeScript types from `schemas/` (`pnpm gen:types`, drift check `pnpm check:types`)
- [x] Plugin contract test: `EventWriter` output validates against `event.schema.json`
- [x] CI: ruff, pytest (Docker tests included), `bench schemas --check`, plugin build and tests

## Weeks 1–2 — task pipeline (Multi-SWE-bench C++)

- [x] Internal task format model (minimal; toy task set for harness tests)
- [x] Multi-SWE-bench C++ importer (`mini`, pinned revision; `full` registered)
- [x] arm64 image builds from per-repo recipes (pinned CMake replaces upstream's x86-64 one)
- [x] Gold-patch validation, run twice for flakiness; test lists re-derived on arm64
- [x] Frozen manifest writer, with dropped instances and reasons
- [x] First manifest (`mswe-mini-cpp-v1`: 49 tasks, dev 24 / test 25); smoke task set (3 tasks)
- [x] `mswe-mini-cpp-v2`: v1 with two rebuilt, revalidated images (the originals were deleted)
- [x] `dev`/`test` split recorded in the manifest (fixed seed, stratified by repository)
- [x] `mswe-full-cpp-v1`: `full` without cpp-httplib, 123 tasks (dev 60 / test 63); the 49 v2
      tasks keep their split (`freeze --keep-splits`), only the 74 new ones are split
- [ ] Recipe for yhirose/cpp-httplib (1 instance; low priority)
- [x] Screen the 36 new `dev` tasks in two stages (A0 3 seeds + A4 1 seed; then 2 more A4 seeds):
      18 new signal tasks, 25 in all (`runs/screen-full-a0`, `runs/screen-full-a4`)

## Week 3 — A0 end to end on smoke tasks

- [x] `runtime`: containers via Docker API (Colima or Docker Desktop), CPU and memory caps
- [x] `adapters`: protocol and `gold` adapter
- [x] `adapters`: pi adapter and agent bundle (volume); turn limit via a pi extension
- [x] Agent settings in config: `agents:` entries (adapter, version, options) with per-adapter
      option models; short form `agent: pi`; included in the config hash
- [ ] Executor prompt as a prompt slot (`executor_guidance`), replacing the adapter's fixed prompt
- [x] Metering proxy: one shared proxy, per-item routes, forced stream usage, `usage.jsonl` +
      `usage.schema.json`; secrets added by the proxy, none in containers
- [x] Usage preflight: refuse endpoints without `usage`; a call without usage fails the item
- [x] Endpoint rewriting so agents only reach models through the proxy
- [ ] Metering with Colima: check which `--proxy-host` its VM reaches (Docker Desktop checked)
- [x] `runner`: work-item expansion, parallel workers (`--parallel`), timeouts, retries
- [x] `grading`: apply patch and test patch in a fresh container, run `eval_command`
- [x] `grading`: F2P and P2P test lists (with the importer)
- [x] Endpoint headers (`headers`, secret `header_env`), `.env` loading, `.env.example`;
      pi `thinking_level_map` and `compat` options
- [x] Task selection in experiments (`split`, `task_ids`); `experiments/baselines.yaml` (A0, A4 on `dev`)
- [ ] ~~Measure the memory split between the local model and the VM~~ (moot while the executor is remote)
- [ ] Measure executor endpoint throughput at `parallel` 1, 2, 4
- [ ] First real A0 item on one `dev` task; check the trace in MLflow

## Week 4 — tracking and operations

- [x] MLflow tracking: runs per arm and item, artifacts, pinned inputs
- [x] MLflow mandatory for `bench run`; item traces from agent logs (pi); arm summary metrics and git commit
- [x] Advisor spans (triggers, briefs, consults) in the item traces
- [x] SQLite ledger and resume
- [ ] Debug mode, `bench shell`, `bench replay`
- [x] `bench report`: per-arm resolve rate with Wilson CI, exit reasons, time, turns; CSV
- [x] Token budget (`limits.max_tokens`, exit reason `token_limit`)
- [x] Tokens and cost in ledger, MLflow, and `bench report` (per arm, per resolved task);
      price table in the experiment
- [ ] Prices for the real models in `experiments/baselines.yaml`
- [x] Deterministic scorers (capability, cost): `bench score`
- [x] Paired comparisons in `bench report`: differences with paired bootstrap CI, McNemar;
      lift over A0 and share of the A0–A4 gap closed; Pareto front of resolve rate vs cost
      (front waits for the ledger's cost columns); `--pairs-csv`; paired metrics in MLflow
- [x] Test-split guard: `bench run` needs `--final` for `test` tasks (ledger `sessions`, MLflow
      tag `lso.final`); `bench report` shows variants tried and final batches

## Data retention (2026-10-03)

- [x] One directory per attempt (`seed-<n>/<config_hash>/attempt-<k>/`), starting empty;
      ledger `attempts` table (spend, status, error per attempt); counted attempt in `items`
- [x] Total spend in `bench report` (all attempts and preflight) next to the counted items'
- [x] Grading and tracking retried on their own from the saved result (also on resume);
      agent artifacts copied out however the run ends; interrupted attempts recorded
- [x] Executor endpoint outages are infrastructure errors (retried, then `failed`), not crashes
- [x] Proxy records failed calls, the attempt, the plugin's request id; `requests.jsonl` and
      the first executor request in full
- [x] Sampling parameters (`temperature`, `top_p`, `sampling_seed`) to pi's `samplingParams`
      and into the config hash
- [x] `grade.json` (F2P/P2P detail, build failure, missing tests, agent's test-file edits,
      grader version); `build_failed` grade reason; full build log kept
- [x] Grading resets test-patch files to base before the test patch (as SWE-bench);
      `bench regrade` re-grades stored patches
- [x] Config hash: manifest version, adapter fingerprint (task prompt, bundle image); task
      image in the ledger key; `item.json` provenance per attempt; git commit on every MLflow
      item run, commits list on arm runs
- [x] Ledger and CSV columns: cached and reasoning tokens, failed calls, prompt hash, level,
      interventions, grading detail; `report.json` per `bench report`
- [x] Trajectory metrics (`metrics.json`, MLflow): turns, tool calls, test runs, compactions,
      retries, context length, first edit, consult, and test run, advice-file uptake
- [ ] Regrade the calibration runs made with grader version 1 (`bench regrade`)
- [ ] Plugin emits the new event fields (`policy_rendered`, `brief_built.role_map`, advisor
      token counts and error status) and sends `X-LSO-Request-Id`; then the plugin Docker
      test passes again

## Weeks 5–6 — advisor plugin

- [x] `advisor-core`: brief builder at L2, consult budget, advisor client, exposure log, event emitter
- [x] `pi-binding`: consult tool, lifecycle hooks, advice injection, reading `advisor.json`
- [x] Plugin bundled into the pi bundle image (esbuild stage); advisor arms load it; e2e Docker
      test with the mock server for both roles
- [x] Planning review and consult tool interventions
- [ ] OTel exporter to MLflow
- [x] Prompt slots (`executor_guidance`, `consult_tool`, `brief`, `advisor_system`,
      `advice_injection`) with `prompts/default/`; placeholder validation (harness side;
      variants `prompts/structured/`, `prompts/hints-only/`)
- [x] Placeholder rendering in `advisor-core` (lists in spec.md, Research design)
- [x] `prompts:` sets in config (directory or base + overrides), hashed by text, written into
      `advisor.json`; sweeps over `advisor.prompts` and `advisor.interventions`
- [x] `consult_requested` event; `prompt_hash` on `advisor_request`

## Week 7 — levels, stuck trigger, exposure scorers

- [x] Levels L0, L1, L3
- [x] Heuristic stuck trigger
- [x] Triggers `on_test_failure` and `periodic`; consult cooldown and advisor answer-token cap
- [ ] First real advisor item (Kimi K3) on one `dev` task: check briefs at each level by hand
- [x] Leakage and re-identification scorers (`leaked_units`, `role_map_leaks`, `--probe` with a
      memorisation floor)
- [ ] Run the probe on the pilot's briefs per level (top-1/top-3 against the floor)
- [x] SWE-bench-Live import (`--dataset live`, pytest parser, Python recipes for conan and
      datamodel-code-generator; `live-smoke-v1`, 10 tasks, all kept)
  - [x] Smoke step 1: A0 7/20 (35%), 6 of 10 tasks at 0/2
  - [x] ~~Smoke step 2: A4 at 2 seeds~~ stopped after 2 items to save Kimi quota; metric is
        H − A0 instead (spec Decision log)
  - [x] Python wording of the advisor prompts (`prompts/case-python`)
  - [x] H-case-back at 2 seeds, with internet: 4/20 vs A0 7/20 (0.26M Kimi tokens)
  - [x] Offline task containers (`limits.internet`, default false; gate container)
  - [x] Offline A0 rerun (no Kimi): 4/20 (online 7/20)
  - [x] Offline test data for nlohmann/json (`:2` images, manifest `mswe-full-cpp-v1-offline1`, gold 20/20)
  - [x] C++ holdout offline: H-case-back and A0, 20 tasks x 4 seeds (`holdout-offline`): 23/80 vs 15/80, p 0.039
  - [x] Turn budget: rerun the `holdout-offline` items that stopped at 80 turns with 120
        turns and 60 minutes, A0 and H on the same tasks and seeds: no change (A0 3/18, H 5/18 at both)
  - [x] Gold check on `test`, offline (manifest `mswe-full-cpp-v1-offline2`): 63/63 (grader v3)
  - [ ] Final run on `test`, offline, pre-registered (`final-offline`): A0 and H-case-back, 63 tasks
        x 2 seeds; seed 0 now, seed 1 after the quota reset on 10-16; analysis after both
  - [x] Final seed 0 done (126/126, none failed; read early at the user's request: A0 22/63, H 21/63)
  - [ ] ~~Final seed 1~~ (not run: Qwen access ended 10-14; final = seed 0, 63 pairs)
  - [ ] Exploratory: the advice in the 6 pairs only A0 solved (4 H build failures)
  - [x] Facts prompts (H-case-facts) from the live-smoke transcripts
  - [x] Gold offline on the 40 dev tasks outside the holdout (40/40 on offline3)
  - [ ] ~~Live-smoke H-case-facts (20 items)~~ (not run: no Qwen)
  - [ ] ~~facts-dev H arms~~ (A0 done, 40/80; H not run: no Qwen)
  - [ ] Later ablation: internet with a block list of the fix sources (after the offline result)
  - [x] C++ results re-read without the attempts that used the network
  - [ ] Plugin: read pytest failures (summary line, `FAILED` ids) for the brief and triggers

## Before the pilot — devtest findings

- [x] Size limits as prompt targets + logged safety ceilings (brief in, advice out)
- [x] Anti-delegation: earned consults, required hypothesis, advice code cap, strictness per arm
- [x] Default prompts rewritten: the executor investigates and fixes, the advisor advises
- [x] "Plan after orientation" and "before done" triggers (`orient`, `before_done`)
- [ ] Revisit `experiments/pilot.yaml` for the new defaults: `max_answer_tokens: 800` is now
      below the 4000 safety ceiling, and `orient`/`before_done` are not in its interventions
- [ ] Smoke run with real models under the default (strict) rules: how often consults are refused
- [x] Scorers: rewards (resolve, partial, gold similarity, cost/exposure-penalised), dependence, leakage
- [ ] Pass the feedback scores to the prompt-search proposer (text, never the acceptance score)
- [ ] Calibrated LLM judge of advice quality (~30 hand-labelled consults first)

## Revised plan (2026-10-05) — before the pilot

See spec, [Revision 2026-10-05](spec.md#revision-2026-10-05-phase-consults-gating-brief-writer).
The pilot below waits for the go/no-go gate.

- [x] Offline uncertainty analysis, end-of-run signals (`scripts/uncertainty-signals.py`,
      `scripts/seed-agreement.py`; 145 A0 runs, current code)
- [ ] Gating signals and thresholds on run prefixes (what a gate sees mid-run)
- [ ] Context cost, before `--final`: ranged/capped reads or dedup of repeated reads, applied to all arms (A4 resends ~750k prompt tokens/run); decision log entry
- [x] run-tests repeats "build failed" at the end of its output (all arms; agent-side wrapper
      in the pi bundle, images unchanged)
- [ ] `L-best3`: three local attempts, local selection (build, tests, reproduction test)
      - [x] A0 at 9 seeds on the 25 gate tasks (`experiments/gate-a0.yaml`, 225 runs; 59 resolved)
      - [x] Local picker `bench pick`: build + existing tests per candidate patch, primary rule fixed
      - [x] `bench pick experiments/gate-a0.yaml` once gate-a0 is done (74 groups: local 25, oracle 38)
- [ ] Consult points `triage`, `plan` (critique of the executor's plan), `review` (candidate
      diffs); steer-don't-solve advisor prompt; uncertainty gating; value-of-consult and leak budget
      - [x] `review`, pick-only: `bench pick --review L3` (advisor-core `review.ts`, `prompts/review/`),
            gated on ≥ 2 distinct usable candidates
      - [x] `bench pick experiments/gate-a0.yaml --review L3` (≤ 75 consults; approved 2026-10-07,
            started early on complete groups): review 28 vs local 25; 1 group times out (fmt-3248 s1)
      - [ ] If review helps: its concerns to the executor for one revision run
      - [ ] `triage` (start consult + repo map), `plan` (orient's question as a plan critique)
      - [ ] Fold `abstractProse` into `buildBrief` at the next deliberate bundle change
- [ ] Gate: 25 signal tasks × 3 seeds, unredacted; go if ≥ 25% of the `L-best3`–A4 gap closed
      - [x] On `review` alone first (no new local runs): 7% of the gap, short (a perfect pick: 30%)
      - [x] Only if short: `experiments/gate-phase.yaml` (H-phase: `plan` + `orient` + `stuck`, L3,
            hints-only; existing triggers, no bundle change; 75 runs): 25/75, equal to `L-best3`'s 25 (0% of the gap;
            A0 at one run: 19.7 expected). No-go
      - [x] `experiments/gate-evidence.yaml` (H-evidence: evidence brief, restore rule; 75 runs):
            61 done, 19/60 paired vs `L-best3` 23 (−12% of the gap). No-go; 14 runs not run (quota)
      - [ ] Where the help is lost: advice uptake and advice correctness vs the upstream fix
- [ ] Optimization loop on 5 dev logic tasks × 2 seeds (`experiments/loop-case.yaml`), one change
      per iteration, then confirm on the held-out dev tasks
      - [x] Case protocol: `report_gate`, `case` prompt set (report, no code in the brief),
            failure slot holds only real build/test output
      - [x] Iteration 1: H-case (one report per run, never reopened): 4/10
      - [x] Empty-turn nudge (all arms)
      - [x] Iteration 2: H-case-close (closing report reviewed by Kimi): fmt-3248 0/2
      - [x] Iteration 3: H-case-tests (guidance: leave a test that encodes the bug failing):
            fmt-3248 2/2
      - [ ] H-case-tests on all 5 tasks; A0 + same guidance line as control
      - [x] Uptake measure per consult (`bench uptake`): iterations 1–3, right 16/20, right and
            fully followed 8/16
      - [x] Iteration 4: H-case-uptake (`experiment_report`, evidence read-back, acceptance
            check, recall is not evidence): 4/10; right and followed 18/23 (H-case 6/9)
      - [x] json-3564: why `test-element_access2` fails after a fix that follows right advice:
            an old `erase(first, last)` bug, hit once the suite runs over `ordered_json`
      - [x] Iteration 5: H-case-users (acceptance check from user code, existing tests to
            extend) on json-2225 and json-3564: 0/4; Kimi did not name the missing context
      - [x] Executor stalls: an empty-turn stop after 3 nudges ends a run with no patch
            (json-2225); an executor stuck in a sub-problem does not come back to consult:
            `come_back_turns`
      - [x] Iteration 6: H-case-back (come-back, stricter closing review) on json-2225 and
            simdjson-644: 3/4; Qwen did not consult right after a come-back
      - [x] H-case-back on all 5 loop tasks: 8/10 (H-case-uptake 4/10, A0 8/45)
      - [ ] H-case-back on held-out dev tasks (the tuning set is 5 of 25)
      - [x] Task-based stuck detection, tuned offline on logged runs: `stuck_report` (failed-call
            burst; phase rules did not separate runs); the report as a gate, not a hint
      - [x] H-case-stuck on the 5 loop tasks, 2 seeds: 7/10; the stuck gate fired once
      - [x] H-case-back on the 20 held-out gate-pool dev tasks, 2 seeds (`holdout-case`):
            14/40; logic 50% vs A0 33%, interface 7% vs A0 19%
      - [ ] Which consults matter (spend Kimi where it changes the outcome):
        - [x] `bench consult-value`: per consult, trigger (gate, prompt, own), Kimi tokens,
              closing verdict, edits after, uptake verdict, run outcome
        - [x] Run it (and `bench uptake`) on `holdout-case`
        - [ ] Replay a run at a consult, advice vs a neutral message, Qwen only after it:
              causal value per consult, no Kimi
          - [x] pi `replay` option: mock server serves the logged replies (pi re-executes every
                call), `agents/pi/replay.ts` answers consults and refusals from the log, then
                live Qwen; `replay.fidelity` compares tool results up to the fork
          - [x] Validate on one run (json-2019 s0, fork at consult 4): 41/43 tool results equal
          - [x] `replay-loop`: the 10 loop H-case-back runs, fork at first and last consult (closing
                consults happen in 3/10 only: the budget of 4 is spent first). Last consult changed
                0/10 outcomes, first 1/10; 2 runs were decided by a middle consult
          - [x] Compaction calls answered from logged summaries, apart from the replies
                (`replay-loop-compaction` reran the 2 corrupted json-2225 s0 forks)
          - [x] Fork at every consult of the runs a middle consult decided (json-2225 s0,
                simdjson-644 s0): `replay-middle`, consults 2 and 3. simdjson-644: consult 3
                decided it; json-2225: no consult did (all forks before 4 fail)
          - [ ] More seeds per fork: one live continuation per branch is a single sample
        - [ ] Ablation arms, one consult kind off each (`experiment_report`, `closing_report`,
              `come_back_turns`), for the paper
        - [ ] Then: skip consults that rarely change the outcome, by rule
      - [x] Restart instead of rescue (Fail-Fast, Restart-Smart): evaluated offline, not built
            (counterfactual −1.0 pt; long runs resolve as often as fresh ones)
      - [x] Failed-call rewriting (Fail-Fast): not built; Qwen repeats a failed call 0.4%
      - [ ] Wrong "done" stops (91% of failures): acceptance checks that reach the hidden tests'
            context
        - [x] H-case-bounds: acceptance table with issue / sibling / keep rows (5 tasks × 2 seeds):
              4/10, = H-case-back rerun; H-case-bounds2 (keep rows reach the changed code) 3/10.
              Stopped: no gain (lab-notes 2026-10-10)
        - [x] H-best3 estimate (no new runs): local 54% vs L-best3 44% on 12 logic tasks, ≈20% gap closed
        - [ ] H-best3 confirm: needs 3 fresh H runs per task (Kimi ×3); ask first
        - [x] H-case-interview: Kimi's first answer is questions about the code, Qwen answers
              from the code in words; sibling rows from the answers (interview-case.yaml):
              2/10, mechanism ran, no gain. Stopped
        - [x] Interface given (FEA-Bench style): the names and signatures the hidden tests need
              added to the task text for every arm; A0 vs advised on the interface tasks. Tests
              bugs vs features (results.md). Decided 2026-10-10 (spec); notes by hand, executor
              only (`interface-given.yaml`): A0 11/16, H 12/16 (without: 18%, 19%).
              Names were the loss; advice adds noise-level gain. 232k Kimi
      - [x] results.md: optimization loop section (iterations 1–6)
- [x] Interim write-up: `docs/results.md`, `docs/linkedin-draft.md` (2026-10-08)
- [ ] If go: brief writer with local retrieval, searched for resolve − λ × leaks; redaction
      levels none / surrogates / abstract
- [ ] If go: larger task pool (decision open), then `--final` on `test`
- [x] Results freeze: `analysis/results.py` -> `docs/results-final.md`, `docs/figures/`; hand labels in `analysis/labels/`
- [x] Paper draft in Markdown (`docs/paper.md`), README status and LinkedIn draft on the final numbers
- [x] MLflow write-up (`docs/mlflow.md`, numbers from `analysis/mlflow_summary.py`)
- [x] Follow-up analyses on the logs: closing verdict as a verifier, picker and union, exposure audit (`docs/results-followup.md`)
- [ ] Optional: equal-time comparison (H against the best of 2 A0 runs on the holdout)
- [ ] Outputs: paper, public repo (README, one-command repro, secrets audit), MLflow write-up,
      LinkedIn post — all from the same figures
- [ ] Faster builds: a shared ccache for run-tests and grading (same base sources recompiled
      every run; replays are all repeats). Builds already use `-j` = container CPU cap; the
      12 cores are full at 4–5 containers × 4. Needs a task-image change → between experiments
- [x] Advisor holds its ground: when the executor contradicts earlier advice, Kimi changes its
      answer only on new evidence (an experiment's output), not on the executor's say-so or
      claims about upstream (fmt-2158, json-3543 s0 in lab notes). An ablation arm vs H-case-back:
      `hold-case` 8/26 vs 13/26, gap already at consult 1 (uptake), not adopted
- [ ] Same-code rerun of H-case-back on the logic holdout (it predates the empty-answer fix),
      before reading arm gaps of a few runs
- [x] Exposure audit (no Kimi): count code lines, signatures and paths in every brief Kimi got;
      Qwen restates declarations in prose (interface-given), so count those too.
      `bench exposure`: case arms 0 pasted code lines or blocks; ~1 brief in 5 has code-like
      inline spans (about 40% verbatim one-line fragments); output carries raw diagnostics
- [ ] Executor-text filter: strip code spans, cap diagnostics before the brief leaves; measure
      the cost in resolve rate
- [ ] Flaky: `test_pi_consults_the_advisor_through_the_plugin`, the advisor span is sometimes
      missing under the `consult` tool span (2 of 4 runs, 2026-10-10)
- [ ] Recall control
  - [x] Interface tasks (`bench tasks interface`): the hidden tests use a name only the fix
        brings in (absent from the base repo and the issue, `git grep` in the task image), a
        header the fix creates, or a file the test patch creates that the fix wires in.
        13/60 dev tasks (fmt-1407 by its moved scope;
        `tasks/manifests/mswe-full-cpp-v1-interface.yaml`)
  - [x] `bench report --exclude`: every gap with and without interface tasks
  - [x] Flag runs whose patch contains those names (recall, not design): `bench recall`;
        A0 interface wins 14/15 carry every name, H-case-back drops the names (2/16 runs vs 26%)
  - [x] Offline analyses (`consult-value`, `recall`, `uptake`, `score`) silently find 0 rows when code
        changes drift an arm's hash: they now warn (`report.stale_warnings`); run them from the old commit
  - [ ] Probe recall per task (Qwen asked for the upstream fix with no repo); prefer tasks
        after Qwen's training cutoff
- Postponed: advice playbook (ACE), decoy briefs, provider splitting, advisor-side retrieval

## Week 8 — pilot

- [x] Pilot config `experiments/pilot.yaml`: 10 `dev` tasks (seeded stratified sample, gold
      patch ≤ 1000 lines), 3 seeds; A0, A4, and 3 prompt sets at L2 (150 items)
- [x] Pilot arms for the help-flow changes: `H-consult-only`, `H-clarify`, `H-memory`,
      `H-surrogates`; `orient_after: 3` explicit (now distinct files) — 300 items
- [x] Help-flow diagnostics: advice uptake (`uptake_rate`), answer length overshoot, skipped
      triggers by reason, `clarify` follow-up tokens; in `bench report` and MLflow
- [x] Planted-leak test for both leak detectors; role-aware rule, follow-ups scanned
- [x] Plugin implements `reserve_for_end`, `clarify`, `memory`, `surrogates`, `trigger_skipped`
      (contracts in 6a1ee51) before the pilot runs those arms
- [x] Trigger timing: `orient` by distinct files read; `stuck` reset by progress (test runs,
      new errors), reverts count, never after passing tests; `before_done` skipped after a
      passing run
- [x] Default prompts: concrete consult moments for the executor; word limit first and last
      and at most 3 next steps for the advisor; conditional prompt sections (`{{#name}}`)
- [ ] Smoke rerun (3 tasks, L2) to check self-consults, stuck timing and answer length
- [ ] Pilot on `dev`: 10 tasks, 3 seeds; arms A0, A4, and 3 help policies (prompt set ×
      initiative); variance estimate for the power analysis
- [ ] Gate A from the research proposal

## Weeks 9–10 — automatic prompt search

- [ ] `search:` config section; `train`/`val` split of `dev`, minibatches weighted toward tasks
      A0 fails and A4 solves
- [ ] `gepa` adapter over `Runner`: evaluate a candidate on a batch; reflective dataset from
      item directories (prompts, events, exit reason, grade log)
- [ ] `bench search`: resumable state in `runs/<experiment>/search/`, candidates with lineage in
      `prompts/search/`, `--export N` to named prompt sets
- [ ] Proposer calls through the metering proxy; search cost in the report
- [ ] Search runs on `dev` with the budget set from the pilot

## Week 11 — confirmation

- [ ] Choose the policies to confirm (before running anything on `test`)
- [ ] Run A0, A4, and the chosen policies once on `test`; paired comparisons; report the number
      of variants tried

## Study 2 on the Mac Studio (2026-12-02)

The plan is [plan-v2.md](plan-v2.md), agreed on 2026-12-02. Study 1 (October, Kimi K3) stays
frozen at seed 0 and is not pooled with new runs: Study 2 is a new cohort with its own
experiments, tasks and advisor. The harness, Docker and the task images stay on the laptop; the
Studio serves the models.

- [x] Phase 0 — Studio bring-up, no cloud spend (2026-12-06: 38/70 vs old 39/70 paired parity, 95.3% cache hit, wall_minutes=75)
  - [x] Laptop disk: pruned 11 stale October pi volumes + private build cache (~7 GB freed inside Docker VM; 66 GB remains in `~/.omlx/models` if needed later)
  - [x] Serve the original Qwen3.8 27B on its own port (`TensorFold/Qwen3.8-27B-MLX-4bit` + `DFlash2`, `:18651`), OpenAI-compatible, with `usage` in streams and `reasoning_effort`
  - [x] Speed and prompt-cache hit rate at parallel 1, 2, 3, 4 (P=1 199 tok/s, P=4 178 tok/s/stream = 713 tok/s agg, 98.9–99.4% cache hit)
  - [x] `wall_minutes` = 40 × (297.2 / 156.8) ≈ 75, fixed before any batch run
  - [x] Executor check: A0 on 35 `dev` tasks × 2 seeds of `facts-dev` (`studio-check`): **38/70 (54.3%)** vs old **39/70 (55.7%)**, 95.3% cache hit, 0 failed calls, `finished=64, turn_limit=6`
  - [ ] ~~Laptop-tier executor: Qwen3.5 9B~~ (not run; replaced by Nemotron 30B-A3B after Qwen3.5 2B and Gemma 4 12B failed screening, 2026-12-12)
- [ ] Phase 1 — results from the Study 1 logs
  - [x] 1A `diff-referee` mode in `picker.py` + `referee.py` (`bench referee`): run on stored `final-offline` (63 pairs) -> v1 **24/63 (38.1%)** vs A0 22, H 21, LocalFilter 21, Kimi verdict 23 (Oracle 27); 8/11 discordant (`runs/final-offline/diff-referee-v1.csv`)
  - [x] 1A v2 with a forced final verdict: **25/63**, 9/11 discordant, +4/−1 against A0 (p = 0.38, CI −1.6..+12.7); 2 pairs skipped for a missing image (`runs/final-offline/diff-referee.csv`)
  - [x] 1A `L-best2` control: the same referee over two A0 rollouts (`experiments/final-offline-a0b.yaml`, 61 tasks, 2026-12-13; `bench referee --experiment-b`). DiffReferee(A0, A0b) 23/61 against DiffReferee(A0, H) 25/61, +2/−4, p = 0.69: within noise; see `docs/study2-results.md` §3.1
  - [ ] 1A DiffReferee on `holdout-offline` (80 pairs)
  - [ ] 1B Second rater, blind to the arm and the outcome, on the 27 discordant pairs and the 163
        closing verdicts; Cohen's kappa
  - [ ] 1B Re-identification probe (`bench score --probe`) on the 502 briefs, against the floor
- [ ] Phase 2 — new task set and test hygiene
  - [x] 2A Plugin reads pytest failures (`observe.ts`)
  - [x] 2B Post-cutoff repository tasks: `rebench-2026-py-v2` (45 Python tasks, 20 `dev` / 25 `test`) and `swebench-pro-ansible-v1` (14 tasks); both too easy for Qwen 27B (A0 10/13 and 13/14 on `dev`). Originally: SWE-rebench V2 or SWE-bench Pro, 60–80 tasks, `dev` and
        `test` split once; four admission gates in the pipeline: no visible test that fails on
        the gold patch, no unstated interface or exact error text, a pure test patch, a
        non-trivial gold patch with tests under 30 s
  - [x] 2C Second domain: Terminal-Bench 2 Verified (`tb2-verified-v2`, 42 tasks, 18 `dev` / 24 `test`), validated offline; became the confirmatory set. Originally: Terminal-Bench debugging subset (30–40 tasks),
        `grade_mode: container`
- [x] Phase 3 — help policy v2 (`H-check`), one plugin bundle build before phase 4
  - [x] 3.1 Consult on a trigger (reasoning stall, failed-command burst, failed tests after an
        edit) instead of on every run; a local finish gate replaces the closing report
  - [x] 3.2 `{{telemetry}}` block in the brief, computed by the harness, no source code
  - [x] 3.3 Two-hypothesis consult tool and the `prompts/check` advisor prompt (no confirmations,
        no design choice without local precedent)
  - [x] 3.4 Optional: `H-skeleton` (declarations and control flow with surrogate names)
- [x] Phase 4 — advisor choice and tuning on `dev` (done in a different form)
  - [x] Advisor pilot on 12 C++ `dev` tasks (`shootout-v2`, `-kimi`, `-self`): H-check 7/11, H-skeleton 8/12, H-code 5/12 (GLM-5.3), H-check 6/12 (Kimi K3.1); all within noise of the 44% A0 mean; GLM-5.3 kept. H-code was run with GLM only.
  - [x] `tb2-dev` matched pilot in place of tuning: A0 8/18, H-self 9/18, H-check 11/18 (1 seed). Did not hold on `test`.
- [x] Phase 5, reduced (2026-12-07, see spec decision log): `tb2-final`, 24 `test` tasks × 2 seeds, Qwen 27B only, A0 / H-self / H-check: **30 / 27 / 26 of 48**, no significant difference ([study2-results.md](study2-results.md)). 28 of 35 H-check briefs carried the edit-telemetry bug, which does not explain the null
  - [x] Nemotron 30B-A3B on `py2026` `dev` (20 tasks, 1 seed): A0 5, H-self 4, H-check 3
  - [x] Rerun `tb2-final` H-check with the telemetry fix (`tb2-final-v2`, pre-registered): **28/48** against A0 30/48, +4/−6, p = 0.75 ([study2-results.md](study2-results.md) §1.1)
  - [ ] ~~H-self v2~~ — stopped at 31/48 items when the project wrapped up (2026-12-19); not reported
  - [ ] Optional: the `rebench-2026-py-v2` `test` split (25 tasks) with Nemotron, pre-registered
- [ ] ~~Phase 5 as planned~~ — pre-registered run on the unseen `test` split, 30–40 tasks × 3 seeds, both
      executors: A0, L-best2, `H-self` ($0 self-critic control), `H-check`,
      `DiffReferee(A0, H-check)` (plus disagreement-only cloud tie-breaker), `H-code`, and one
      seed of `H-check` with a second advisor
- [x] Productize plugin (`plugin/mcp-server/`): configurable `test_command` in `advisor-core` +
      standalone stdio MCP server wrapping `advisor-core` for daily use in Claude Code,
      Antigravity, Cursor, Codex, and `pi`
- [x] Open before phase 4
  - [x] `H-code` sends source code to a cloud advisor. Exception approved 2026-12-05 (logged in
        `spec.md`): allowed strictly for the labelled `H-code` ceiling arm on public benchmark
        code only.
  - [x] The cloud provider: OpenRouter (`https://openrouter.ai/api/v1`, pinned provider and dated
        model IDs), with `GLM-5.3` primary and `Kimi K3.1 Pro` for shootout + 1-seed transfer.
- [ ] Write-up after Study 2
  - [x] `study2-results.md` corrected (2026-12-12); spec decision log, README status and the paper addendum updated
  - [ ] Archive the Study 2 runs like the October archive (`docs/data.md`)
  - [x] Merge `data-fixes` into `main`

## Study 3 — the advisor writes tests ([plan-v3.md](plan-v3.md))

Parked 2026-12-19 after the ABC gate failed; the open items below are not planned.

- [x] Plan drafted; builder decided (Claude in the working sessions)
- [x] Scrape ABC472–488 E–G, fetch editorial references, AtCoder-like judge image (`Dockerfile.v3`)
- [x] Hidden tests: brute force + generator per problem, `hidden.py` validation; 42 kept, 9 dropped
- [x] Images, manifest, `dev`/`test` split fixed (15/27); `experiments/atcoder-v3-gate.yaml`
- [x] Phase 0 headroom gate: A0 on 15 `dev` × 1 seed: **failed** (12/15 solved; 0 of 3 failures pass the samples)
- [x] ARC set: 15 ARC228–234 B–D problems, brute-force-judged hidden tests
- [ ] ARC headroom gate: A0 on the 15 ARC problems × 1 seed (after H-self v2)
- [ ] Phase 1 offline test power: GLM vs Qwen vs checklist tests against A0 solutions
- [ ] Phase 2 agent study: `test` split (add ARC problems to reach ~40), A0 / H-tests / H-self-tests

## Study 4 — the executor looks facts up (exploration, 2026-12-16/17)

Parked 2026-12-19: exploration only, no result to report.

- [x] tb2 pilots with GLM-5.3-Flash, H-ask (`prompts/ask`): 15 tasks, 0 questions
- [x] `consult_fields` setting; `prompts/lookup` (tool framed as offline search)
- [x] SciCode dev tasks (`scripts/build_scicode.py`, 13/15 valid, `-bg` background variants) and smoke run
- [ ] Advisor rule: no quoting or reconstructing named projects (SciCode provenance recall)
- [ ] If resumed: SciCode 13 dev × 2 seeds, A0 vs H-lookup vs background ceiling; ask→self control
