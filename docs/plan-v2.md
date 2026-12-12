# Research & Execution Plan v2: Squeezing Signal from a Code-Free Cloud Advisor

Created: 2026-12-02  
Status: Ready to execute (companion to `docs/spec.md` and `docs/roadmap.md`)

---

## 1. Diagnosis Summary: Why Study 1 Washed Out & How v2 Fixes It

Study 1 (`holdout-offline` + `final-offline` seed 0 + 502 hand-labelled consults) is **not wasted work**—it cleanly isolated four structural bottlenecks that cancelled out the signal on unscreened tasks (`35%` A0 vs `33%` H-case-back):

1. **Mechanism Cancellation (`docs/results-final.md`):**
   - **Adversarial checks help:** When the advisor flags missing evidence or edge cases (`25%` of consults), H wins (`10 vs 6` discordant; `7/15` H wins).
   - **Blind design selection & endorsement hurt:** `62%` of consults (`312/502`) are pure confirmations (`1 vs 5` discordant), and `6/12` A0 wins come from the advisor choosing or rubber-stamping a wrong design based solely on Qwen's prose pitch (approving `33%–63%` of failed patches at closing review).
2. **Unconditional Gate Tax on Easy Tasks (`docs/mlflow.md`, `docs/lab-notes.md`):**
   - Forcing `report_gate` + `experiment_report` + `closing_report` on **every** task adds `+14–17` turns, doubles `turn_limit` stops (`20/63` vs `10/63`), and loses `6/22` tasks Qwen solved solo (`4` via broken builds). Meanwhile, `replay-loop` showed closing reviews flipped `0/10` outcomes.
3. **Unit-Test & Contamination Pathologies (`docs/task-pipeline.md`, `docs/lab-notes.md`):**
   - `27%–40%` of `mswe-full-cpp-v1` tasks are **hidden-interface tasks** (tests call unstated maintainer symbol names or exact error prose like `"on"` vs `"with"`).
   - Base-commit tests sometimes assert the *old buggy behavior* while edits to tests are banned (`analysis/last_check.py`), gaslighting local `run-tests`.
   - Naive file-path `gold_patch` / `test_patch` splits delete valid agent code in `6/123` tasks, and pre-cutoff famous C++ repos reward verbatim recall (`bench recall`).
4. **Missing "Price of Privacy" Ceiling:**
   - Full-agent `A4` (~800k tokens/item) was too costly for `test`. Without `H-code` (same local executor + consult budget, but code/diff attached), a null cannot separate *"hiding code destroys value"* from *"consulting doesn't help a 27B executor here even with code."*

### Rule on Study 1 Data Hygiene
Do **not** pool new runs with October's `final-offline` seed 0 as "seeds 1–2 of the same experiment":
- Both the executor host (`limits.wall_minutes` is inside `config_hash`) and the advisor weights (`old Kimi K3` checkpoint is gone) have changed.
- Keep October's `Kimi K3` runs frozen as **Study 1 (Diagnostic Baseline: why naive prose-consulting cancels out)**, and run v2 as a clean **Study 2 cohort**.

---

## 2. Model & Budget Strategy (~$13–$24 Total Out-of-Pocket)

### Executor Tiering (Trusted Local Hardware — $0/token)
Testing across **Dense vs. Sparse-MoE local executors** is a major upgrade over a single `27B` point: it removes Limitation #1 in `docs/paper.md`, tests a novel architectural hypothesis (*do ultra-sparse 3B–6B-active MoE agents gain more from a 40B–104B-active cloud critic than a 27B dense agent?*), and cuts dev iteration wall-clock time on the Mac Studio by **5–8×**:

- **Fast Sparse-MoE Executor (`Qwen-Next` — `Qwen3-Coder-Next` 80B-A3B, `Qwen3-Next-80B-A3B`, or `Qwen3.8-Flash-Next` 125B-A6B):**
  - **Role:** Primary **fast dev-loop executor** + main **MoE executor arm** (never use as the blind advisor: at 3B–6B active params/token and local availability, it belongs in the executor seat).
  - **Why it shines here:** On Apple Silicon memory bandwidth, `3B–6B` active params runs **5–8× faster** than `27B` dense (100+ tok/s, plus Gated DeltaNet hybrid attention keeps KV cache tiny so `parallel=4–6` won't hit the October cache cliff). Cognitively, sparse MoEs have huge API/tool fluency (`80B–125B` total) paired with narrow per-token active compute (`3B–6B` active)—making a high-active-param cloud falsifier (`40B–104B` active) a natural complement.
  - *Note:* If yours is `Qwen3-Coder-Next`, its solo `A0` score on easy tasks is strong (~44% on SWE-bench Pro), so pair it with the harder multi-file `SWE-bench Pro` / `SWE-rebench V2` tasks in Phase 2 to avoid ceiling compression.
- **Workstation Dense Executor:** `Qwen/Qwen3.8-27B` dense (27B active/token; bridges directly to Study 1, ~3× slower on Studio).
- **Laptop Dense Executor:** `Qwen/Qwen3.5-9B` dense (~9.7B active/token; fits 16–32 GB laptops, wide advisor headroom).
- *(Avoid unofficial community `-Distill` or abliterated builds.)*

### Advisor Selection (Untrusted Cloud API + 1-Seed Transfer Check)
- **Do NOT run a full $N \times M$ grid of executors and advisors.** Fix **one primary cloud advisor** for tuning and the scaling curve, then run **one 1-seed zero-shot transfer check** (`~$2–$4`) with a second advisor at the end (no prompt retuning) to prove prompt transferability.
- **Do NOT use local `GLM-5.3-Flash` (320B MoE / 18B active) on the Studio as the advisor to `Qwen 27B`:**
  1. Active parameter gap (`18B` quantized vs `27B` dense) is too narrow for blind advice.
  2. Co-hosting with `Qwen 27B` squeezes KV/prompt-cache memory on 256 GB.
  3. Breaks the cloud-privacy threat model (if the advisor runs on your own machine, you would give it the code directly).
  - *Keep Studio `GLM-5.3-Flash` for $0 harness smoke tests (or at most as an optional "Laptop `9B` -> On-Prem Server `GLM-5.3-Flash`" zero-cloud control).*
- **Do NOT run `A4` (full cloud agent, ~0.8M tokens/item) or renew a $100/mo flat subscription.**
  - Use **`H-code`** (~25k input + ~4.5k output tokens/item) as the ceiling instead—20× cheaper and a cleaner scientific control (isolates code visibility while holding executor and turn budget constant).

| Advisor Option (Pay-As-You-Go API) | `H-prose` / item (~9k in, 3.6k out) | `H-check` (selective, ~55% fire rate) | `H-code` ceiling / item (~25k in, 4.5k out) | **Full v2 Study (`27B` + `9B` + 1-seed transfer, ~550 items)** |
| :--- | :---: | :---: | :---: | :---: |
| **`GLM-5.3`** (`750B / 40B active`, `$1.40/$4.40/M`, `$0.26` cached; `temp=1.0`, `reasoning_effort=high/max`) | ~$0.029 | **~$0.016** | ~$0.041 | **~$24** (`27B` + `Qwen-Next` + `9B` + 1-seed transfer) |
| **`Kimi K3.1 Pro`** (`2.8T / 104B active`, `$2.00/$10.00/M`, `$0.30` cached) | ~$0.055 | **~$0.030** | ~$0.075 | **~$44** (`27B` + `Qwen-Next` + `9B` + 1-seed transfer) |

*(If sunk Kimi Code plan quota is still sitting unused, spend those ~3M tokens first at $0 marginal cost, then switch to pay-as-you-go API.)*

---

## 3. Phased Execution Plan

### Phase 0 — Mac Studio Bring-Up & Throughput Calibration ($0)
- [ ] **Laptop disk:** Free ≥ 30 GB on the laptop without pruning pinned task images (move `runs/archive` and superseded run dirs to the Studio).
- [ ] **Serve `Qwen3.8 27B` (original weights, 8-bit vs 4-bit check):** Expose OpenAI-compatible `/v1/chat/completions` with streaming `usage` and `reasoning_effort`.
- [ ] **Concurrency & prompt-cache check:** Benchmark `parallel` = 1, 2, 3, 4. Keep prompt-cache hit rate ≥ 85% (in October, `parallel=6` collapsed cache hits `94% -> 19%` and spiked p50 latency `1.3s -> 23s`).
- [ ] **Fix `wall_minutes` before batch runs:** Set `wall_minutes = round(40 * (t_studio / t_old))` so slower local inference never truncates `H` runs prematurely.
- [ ] **Executor parity check (`facts-dev`, `A0` only, no cloud spend):** Verify resolve rate, median turns, tool-call nudges, and exit reasons look healthy on 20–40 `dev` tasks.

---

### Phase 1 — Zero-API Quick Wins on Stored Study 1 Logs ($0–$2)

Before building new tasks or changing the plugin, extract two high-value results from the runs **already on disk**:

#### 1A. Local Differential-Test Referee (`DiffReferee(A0, H)`) — $0 API Cost
In `docs/results-followup.md`, `A0` (`35%`) and `H` (`33%`) fail on *different* tasks: **`A0 ∪ H` is `43%` overall (`27/63`) and `54%` on logic tasks (`25/46`)**. Kimi's prose verdict failed as a picker (`37%`) because Kimi could not see or run the patches—but **local `Qwen 27B` can**.

- [ ] Extend `harness/src/llm_second_opinion/picker.py` with a `diff-referee` mode:
  1. Fast filter: discard empty patches, patches that fail to build, or patches that break more visible tests than base (already in `bench pick`).
  2. If both `patch_A0.diff` and `patch_H.diff` survive and are non-identical, launch one local `pi` referee container (offline, max 12 turns, `Qwen 27B`) given `<issue>`, `patch_a.diff`, and `patch_b.diff` (shuffled labels `A`/`B` to avoid position bias).
  3. Referee instruction: *"Find a concrete input where Patch A and Patch B behave differently, write and run a minimal reproduction test against both, and output `PICK: A` or `PICK: B` based on `<issue>`."*
- [ ] Run `diff-referee` over the stored `holdout-offline` (80 pairs) and `final-offline` (63 pairs) patches. Compare against `A0`, `H`, `Kimi-Verdict Picker`, and `L-best2` (where 2 `A0` seeds exist).

#### 1B. Harden Study 1's Exploratory Claims (~$1–$2)
- [ ] **Blinded second rater:** Strip arm names and outcomes from the 27 discordant pairs and 163 closing verdicts in `analysis/labels/`, run a blinded second rating pass (human or calibrated rubric + human adjudication), and report Cohen's $\kappa$.
- [ ] **Re-identification probe (`bench score --probe`):** Run the existing re-identification scorer on Study 1's 502 briefs against the issue-only memorization floor to quantify how often the cloud model identifies the repo/file despite `<1.3%` source-window overlap.

---

### Phase 2 — Rebuild the Eval Set & Fix Unit-Test Hygiene

Replace memorized, hidden-interface C++ PR tests with **post-cutoff tasks and clean behavioral tests**.

#### 2A. Plugin Parser Fix (Required Before Any Python / Terminal Task)
- [ ] Update `plugin/advisor-core/src/observe.ts` (`testRun` / `buildOrTestFailure`) to parse **`pytest` output** (`FAILED path::test_name`, `=== N failed ... ===`, syntax/import errors), including when piped through `tail` or `tee`.

#### 2B. Primary Repo Benchmark: Post-Cutoff `SWE-rebench V2` (or `SWE-bench Pro`) + 4-Rule Test-Hygiene Gate
Target **60–80 tasks** (Python/Go/C++, `base_date >= 2026-06` where possible; split `dev`/`test` 50/50 once with seed 0, stratified by repo). Enforce **four automated admission gates** in `harness/src/llm_second_opinion/pipeline/validate.py` and `interface.py` before freezing the manifest:

1. **No Lying Visible Tests (Honest `run-tests` Oracle):**
   - During validation, apply `gold_patch` *without* `test_patch` and run `run-tests`.
   - Any pre-existing test that fails under `gold_patch` alone is asserting the old buggy behavior. Automatically mark/xfail or strip that obsolete assertion in the task image so `run-tests` **never fails on a correct fix**.
2. **No Unstated Interfaces or Exact Error-Prose Traps:**
   - Extend `interface.py` to check both new symbols *and* new string literals asserted in `test_patch` that do not appear in `problem_statement` or the base repo.
   - **Rule:** Either drop those candidates, or automatically place required public signatures/constants into `Task.interface` (given to all arms as part of the spec, never hidden in tests).
3. **Pure `test_patch` Split:**
   - Reject any candidate where `diff_files(test_patch)` modifies non-test source files or defines helpers imported by production code (eliminates the `Catch2-2394` / `Catch2-2187` bug).
4. **Non-Trivial Diagnostic Scope & Fast Feedback:**
   - Require `gold_patch` touching `>= 2` files or `>= 20` changed lines (skipping 1-line typos where a 27B model needs zero architectural help) and test-suite runtime `< 30s`.

#### 2C. Optional Second Domain: `Terminal-Bench` (2.1 / 4.1 Debugging Subset, 30–40 Tasks)
- [ ] **Task filter:** Keep only tasks with pre-existing local code, services, logs, or data pipelines to debug (drop pure greenfield *"install package X"* tasks that have nothing private on disk).
- [ ] **Grader mode (`harness/src/llm_second_opinion/grading.py`):** Add `grade_mode: "container"` alongside `"patch"`. Instead of `git diff` into a fresh container, stop the agent process, copy the hidden `tests/` verifier directory into the container, and execute `pytest`.

---

### Phase 3 — Advisor Algorithm v2 (`H-check`)

> **Config-hash note:** Bundle all TypeScript changes in `plugin/` and `agents/pi/` into **one deliberate bundle build** (`bench schemas` -> `pnpm gen:types && pnpm build && pnpm test`) before starting Phase 4 runs so config hashes never drift mid-experiment.

#### 3.1 Risk-Gated Escalation ("First, Do No Harm") — `session.ts` & `triggers.ts`
- Turn **off** unconditional pre-edit `report_gate` and `experiment_report`.
- Let the executor work solo until an **objective risk/friction trigger** fires:
  1. **Reasoning / Search Stall:** Single-turn reasoning tokens `> 12,000` (calibrated on Phase 0 Studio token scale; AUC `0.70` failure signal) OR `> 15` turns without an edit.
  2. **Execution Friction:** `>= 3` failed commands in the last 8 tool calls (`stuck_report`) OR `2` consecutive failed `run-tests` runs after an edit.
  3. **Hard Local Finish Gate (replaces prose `closing_report`):** When the executor attempts to stop:
     - **Block & require fix/consult** if: (a) `run-tests` has not run since the last edit, (b) `build_failed` is true, (c) any visible P2P test newly fails vs. base, or (d) no reproduction command/test transitioned **Red -> Green** during the run.
     - **Allow immediate `$0` finish** (0 consults) if: Red -> Green verified, build clean, 0 broken visible tests, and no prior friction trigger fired.

#### 3.2 Unforgeable Zero-Code Telemetry (`{{telemetry}}`) — `brief.ts`
- Add a harness-computed `{{telemetry}}` block to every brief (0 lines of source code leaked, immune to executor spin):
  - `Turn / budget`: current turn, consults remaining.
  - `Repro Red->Green`: whether the session observed a failing test/repro command later pass after an edit (`YES` / `NO`).
  - `Latest post-edit check`: `PASS` / `BUILD_FAILED` / `TESTS_FAILED (N failing)` / `NOT_RUN`.
  - `Diff footprint`: `F files edited (+A / -D lines)`, plus warning if mirror/amalgamated files exist untouched.

#### 3.3 De-Anchored Two-Hypothesis Falsifier — `consult_tool` & `prompts/check/`
- **Consult tool inputs:** `hypothesis_a` (primary root cause & planned change), `hypothesis_b` (strongest alternative location/cause seen in the repo), `local_precedent` (how sibling functions/tests in the repo handle the same case, with counts), and `question`.
- **Advisor system prompt (`prompts/check/advisor_system.md`):**
  - **Hard bans:** Never say `"Confirmed"` or `"Done"`. Never pick Design A over Design B when local precedent is missing.
  - **Required output format (<= 250 words):**
    1. **Telemetry Contradiction Check:** Flag any mismatch between the executor's claim and `{{telemetry}}` / `{{error}}`.
    2. **Crucial Experiment (`A` vs `B`):** One local command/test with explicit branching (`If output shows X -> implement A; if Y -> implement B`).
    3. **Two Adversarial Breakage Probes:** Two concrete boundary cases, caller contexts, or sibling overloads/types most likely to fail under the proposed patch.

#### 3.4 Optional `L1.5` Privacy Point: Surrogate Structural Skeletons (`redact.ts` + `clarify`)
- Enable `clarify: true` (max 1 per consult) + `surrogates: true` (`RoleMap` in `redact.ts`) with a new `SKELETON <file_or_symbol>` handler that returns *only* declarations and control-flow headers (`if/for/return/catch` structure, bodies elided) with identifiers mapped to deterministic surrogates.
- Gives a genuine multi-point **Privacy–Utility Pareto curve**: `A0` (0 bits) -> `H-check` (prose + telemetry) -> `H-skeleton` (surrogate structure) -> `H-code` (raw code/diff).

---

### Phase 4 — The $1.50 Advisor Gate & `dev` Tuning

1. **$1.50 Headroom Shootout (`12` `dev` tasks × `1` seed):**
   - Run `A0` ($0), `H-code` with **Cloud `GLM-5.3`** (~$0.50), and `H-code` with **Cloud `Kimi K3.1 Pro`** (~$0.90).
   - **Stop/Go Gate:** Lock in `GLM-5.3` if it matches `Kimi K3.1 Pro` and beats `A0` by `>= 15 pt` when given code; pay the extra ~$10 for `Kimi K3.1 Pro` only if its `H-code` ceiling is meaningfully higher. If *neither* beats `A0` with code visible on the new benchmark, adjust executor size (`14B` / `8B`) or task difficulty before proceeding.
2. **Tune `H-check` on `dev` only (`20–25` tasks × `2` seeds, ~`$2–$4`):**
   - Verify risk-gate fire rate sits around `45%–65%` (skipping easy `A0` wins, catching failures).
   - Check `0` lost `A0` wins on clean tasks and `< 10%` confirm-only answers.

---

### Phase 5 — Pre-Registered Confirmatory Run (`--final` on Unseen `test`)

Lock prompts, config hashes, and analysis script **before** touching `test` (`30–40` unseen clean tasks × `3` seeds = `90–120` pairs):

| Arm | Executor(s) | Description | Scientific Question Answered |
| :--- | :--- | :--- | :--- |
| **`A0`** | `Qwen-Next`, `Qwen3.8-27B`, `Qwen3.5-9B` | Executor solo | Local floor across Sparse-MoE (`3B–6B` active) vs. Dense (`9B`, `27B`) |
| **`L-best2`** | `Qwen-Next`, `Qwen3.8-27B`, `Qwen3.5-9B` | 2 `A0` seeds + local `DiffReferee` | Compute-matched local baseline ($0, 0 exposure) |
| **`H-self`** | `Qwen-Next`, `Qwen3.8-27B`, `Qwen3.5-9B` | Same `H-check` protocol, local model as advisor ($0) | **Protocol vs. Frontier split:** separates structured falsification + `local_finish_gate` (`H-self - A0`) from true frontier-critic lift (`H-check - H-self`) |
| **`H-check`** | `Qwen-Next`, `Qwen3.8-27B`, `Qwen3.5-9B` | Risk-gated v2 blind falsifier (Primary Advisor) | **Main test & Architecture Law:** Do fast sparse-MoE (`3B–6B` active) and laptop (`9B`) agents gain more from a `40B–104B`-active cloud critic than `27B` dense? |
| **`DiffReferee(A0, H-check)`** | `Qwen-Next`, `Qwen3.8-27B`, `Qwen3.5-9B` | 1 `A0` + 1 `H-check` + local `DiffReferee` (with optional disagreement-only cloud tie-breaker test) | **Main practical test:** Does `A0 + H` (or disagreement-only tie-breaking) beat `L-best2` at equal local runs? |
| **`H-code`** | `Qwen-Next`, `Qwen3.8-27B`, `Qwen3.5-9B` | Same triggers as `H-check`, raw code/diff in brief | **Price of Privacy:** Exact resolve-rate gap between code-free and code-visible advice |
| **`H-check-transfer`** *(1 seed)* | `Qwen-Next` (or `27B`) | `H-check` with **2nd Cloud Advisor** (zero-shot, no retuning) | **Generalisation:** Do the v2 prompts transfer to another frontier advisor out-of-the-box? |

- **Primary statistics:** Paired task-clustered bootstrap 95% CI (10,000 resamples), exact two-sided McNemar on discordant pairs, `pass^3` consistency, advisor USD per extra resolved task, and `--probe` re-identification rate vs. floor.

---

## 4. Parallel LinkedIn Series & Resume Mining Plan

Do **not** wait until Phase 5 finishes to publish. Posts 1–4 use **verified metrics already in your repo** and can go out weekly while Phases 0–4 run:

### LinkedIn 5-Part Engineering Series

1. **Week 1 — *"Why my coding agents hit 98% resolve rate: they were `curl`-ing the PR from GitHub"***
   - **Source:** `docs/mlflow.md` (lines 120–124), `docs/lab-notes.md` (2026-10-10).
   - **Numbers:** Mined 1,540 MLflow traces (54,438 tool calls); caught cloud agents (`40/100` runs, `98%` vs `72%`) and local 27B agents (`58/386` runs, `72%` vs `25%`) hitting GitHub APIs/tarballs—plus `33%–89%` hidden-symbol memorization offline (`bench recall`). Show the air-gapped Docker TCP forwarder gate + `git grep` contamination detector.
2. **Week 2 — *"+17 points on holdout, -2 points on pre-registered test: how task screening fools agent builders"***
   - **Source:** `docs/linkedin-draft.md` + `docs/results-final.md`.
   - **Numbers:** `19% -> 29%` (`+17 pt` logic, `p = 0.021`) on screened tasks -> `35% vs 33%` unscreened. Hand-labelling 502 consults exposed **Prosecutor (`+` checks, `7/15` wins) vs. Sycophant (`62%` confirmations, `6/12` losses, `63%` false approvals)**.
3. **Week 3 — *"Counterfactual Replay for Agents: proving whether turn 18's advice caused turn 47's fix"***
   - **Source:** `harness/src/llm_second_opinion/replay.py`, `docs/lab-notes.md` (2026-10-07..09).
   - **Numbers:** Replaying live container sessions (`41/43` identical tool outputs to the fork, isolating compaction summaries) proved closing reviews changed `0/10` outcomes while mid-run checks flipped runs. Bonus systems lessons: the `109 GB` `/tmp` bash-loop bomb (`SIGXFSZ` ulimit fix) and the KV prompt-cache cliff (`94% -> 19%` cache hit above 4 parallel agents, `1.3s -> 23s` p50 latency).
4. **Week 4 — *"5 lines of function signatures beat a 2.8T cloud model (`18% -> 69%`): what's broken in SWE-bench unit tests"***
   - **Source:** `docs/task-pipeline.md`, `interface-given` in `docs/results-final.md`.
   - **Numbers:** Auditing 123 arm64 C++ builds: `set -e` inflating test lists `98x`, stale binaries passing broken patches, `test_patch` wiping out valid fixes, and `interface-given` lifting solo Qwen `18% -> 69%` with zero cloud tokens. Introduce the 4-rule Behavioral Test-Hygiene Gate.
5. **Week 5 (After Phase 5) — *"Can $0.02 of blind cloud critique make a 9B laptop model code like a 27B workstation model?"***
   - **Source:** Phase 1A + Phase 5 scaling curve (`Qwen3.5-9B` vs `Qwen3.8-27B` across `A0`, `H-check`, `DiffReferee`, `H-code`).
   - **Hook:** How banning confirmations, gating on reasoning-token entropy (`0.70` AUC), injecting unforgeable zero-code telemetry, and running a local differential-test referee unlocked `A0 ∪ H` complementarity and measured the exact **Price of Code Privacy** across laptop (`9B`) and workstation (`27B`) executors.

---

### Ready-to-Use Resume Bullets (Staff AI / Agentic Systems / Applied Research)

- **Privacy-Preserving Dual-Model Coding Agent (`TypeScript`, `Python`, `Docker`):** Designed a local-executor / cloud-critic coding architecture (`Qwen 27B` + frontier cloud advisor) with host-side credential proxying, deterministic identifier-surrogate redaction (`L0–L3`), unforgeable zero-code harness telemetry, and window-level leakage + re-identification auditing (`<1.3%` source overlap across 502 cloud consults).
- **Distributed Agent Evaluation & Counterfactual Replay Platform (`MLflow`, `SQLite`, `arm64`):** Built a reproducible containerised benchmark harness across **1,540 agent trajectories (54,438 tool calls, 1.64B tokens)** featuring post-hoc span-tree reconstruction, deterministic trajectory fork-and-replay for causal consult attribution, and air-gapped network gating after trace forensics uncovered autonomous upstream PR fetching (`72%` vs `25%` resolve inflation).
- **Entropy-Gated Escalation & Local Differential Verification:** Diagnosed check-vs-endorsement cancellation across 502 consults via paired bootstrap and exact McNemar tests; engineered reasoning-entropy triggers (`0.70` AUC failure predictor), competing-hypothesis falsifier prompts, and local differential-test tournaments at `~25x` lower cloud token cost than full delegation.
