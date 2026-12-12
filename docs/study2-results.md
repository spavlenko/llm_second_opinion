# Study 2 Results — Privacy-Preserving Blind Falsifier (`H-check`) & Local `DiffReferee`

**Date:** 2026-12-12  
**Hardware:** Local Mac Studio (M5 Ultra, 256 GB unified memory, TensorFold 1.4.1 Metal) + Docker Desktop offline containers (`--network=none`; only local metering proxy reachable).  
**Primary Executor:** `Qwen3.8-27B-MLX-4bit` + `DFlash2` (`160k` context)  
**Small-Active Executor (H2):** `NVIDIA-Nemotron-3.5-Lightning-30B-A3B-MLX-4bit` (`3B` active params, `485 tok/s`, `97.3%` prompt cache)  
**Cloud Advisors:** `z-ai/glm-5.3` (`$0.07/M` in, `$1.40/M` out) and `moonshotai/kimi-k3.1-pro` (`$0.25/M` in, `$8.10/M` out) via OpenRouter.

---

## Executive Verdict

Across **two held-out confirmatory test sets** (Study 1 `final-offline`, `n=63` C++ SWE-bench tasks; Study 2 `tb2-final`, `n=48` unseen Terminal-Bench 2.0 runs) plus a **small-active-param capability-gap smoke test** (`py2026-nemotron-dev`, `n=20` post-cutoff 2026 Python git repos):

1. **Mid-trajectory zero-code blind prose advice (`H-check` L1) never beat `A0` solo** — and never beat a strictly matched `$0` local self-critic (`H-self`) — regardless of benchmark, executor tier (`27B` dense vs `3B`-active MoE), or cloud advisor (`Kimi` vs `GLM-5.3`).
2. **Post-hoc local `DiffReferee` v2 (100% local, `$0` cloud, `0%` code exposure) DID cleanly beat `A0`:** on Study 1's held-out `final-offline` (`n=63`), `DiffReferee` reached **`25/63 (39.7%)`** vs `A0` `22/63 (34.9%)` (**`+4.8 pp`**), `H-case-back` `21/63 (33.3%)`, and `LocalFilter` `21/63 (33.3%)`, winning **`9/11 (81.8%)`** discordant pairs with `0` fallbacks.
3. **Privacy scrubber held 0% verbatim leakage at scale:** across **65/65** `H-check` briefs (`tb2-dev`, `tb2-final`, `py2026-nemotron-dev`), `bench exposure` measured `0` verbatim source spans, `0` fenced code blocks, and `0` output-code lines (`role_map_leaks = 0`, `probe_repo_top1 = 0.000` on TB2). On memorized public C++ repos, however, scrubbed executor prose still lifted advisor re-ID (`file_top1` `0.429 → 0.714`) above the issue-only floor.

---

## 1. Pre-Registered Confirmatory Result: Terminal-Bench 2.0 Verified (`tb2-final`)

* **Manifest:** `tasks/manifests/tb2-verified-v2.yaml` (`split: test` = **24 completely unseen tasks**: `9 hard`, `15 medium`, `seeds: 2` = **48 paired items/arm**, 144/144 items done, `0` errors, `0` crashes, 100% offline).
* **Locked strictly matched configs:** `45m / 100t`, `120k/110k`, `no_edit_stall_turns: 25`, `max_consults: 6`, `max_answer_tokens: 16000`, `local_finish_gate: false`.

| Arm | Overall (`n=48`) | `hard` (`n=18`) | `medium` (`n=30`) | `pass@2` (`s0 ∪ s1`) | Avg Time | Consulted | Advisor Out Tokens | Cloud Cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`A0`** (`Qwen3.8-27B` solo) | **30/48 (62.5%)** | **8/18 (44.4%)** | **22/30 (73.3%)** | **17/24 (70.8%)** | 914s | 0/48 | 0 | $0 |
| **`H-self`** (`Qwen3.8-27B` L1 self-critic) | **27/48 (56.2%)** | **5/18 (27.8%)** | **22/30 (73.3%)** | 15/24 (62.5%) | 1,103s | 20/48 | 316,844 | $0 |
| **`H-check`** (`z-ai/glm-5.3` L1 cloud) | **26/48 (54.2%)** | **4/18 (22.2%)** | **22/30 (73.3%)** | 15/24 (62.5%) | 961s | 21/48 | **44,089** | **$0.0657** |

* **Paired statistics (10k task-clustered bootstrap 95% CI, exact two-sided McNemar):**
  * `H-check` vs `A0`: **`-8.3 pp`** (CI `[-20.8, +6.2] pp`, `p = 0.344`, discordant `+3 / -7`; consulted subset `6/21` vs `8/21`, `+1 / -3`).
  * `H-check` vs `H-self`: **`-2.1 pp`** (CI `[-10.4, +4.2] pp`, **`p = 1.000`**, discordant `+2 / -3`).
  * `H-self` vs `A0`: **`-6.2 pp`** (CI `[-16.7, +6.2] pp`, `p = 0.453`, discordant `+2 / -5`).
* **Ceiling comparison:** Two independent local `A0` seeds (`A0 s0 ∪ s1 = 17/24 = 70.8%`, `+8.3 pp`, `$0` cloud) outperformed even an *oracle* picker over `(A0, H-check)` (`33/48 = 68.8%`, `+6.3 pp`).

*(Contrast with the `n=18` × 1-seed `tb2-dev` pilot, where `A0` `8/18` → `H-self` `9/18` → `H-check` `11/18` [`hard` `0/8 → 4/8`] looked strongly positive before washing out completely on the `n=48` unseen `test` split — a textbook illustration of why pre-registered held-out `test` splits are essential.)*

---

## 2. Capability-Gap Smoke Test: `3B`-Active Executor on Post-Cutoff 2026 Python (`py2026-nemotron-dev`)

* **Manifest:** `tasks/manifests/rebench-2026-py-v2.yaml` (`split: dev` = **20 Jan–Mar 2026 Python git repos** with native `/opt/lso/run-tests` and `local_finish_gate: true`; **25 unseen `test` tasks kept untouched**; all 3 harness/plugin bug fixes active; 60/60 items, `0` errors).

| Arm | Resolved (`n=20`) | Avg Time / Turns | Consulted | Advisor Out Tokens | Cloud Cost | Discordant vs `A0` |
|---|---:|---:|---:|---:|---:|---:|
| **`A0`** (`Nemotron-30B-A3B` solo) | **5/20 (25.0%)** | 166s / 66.8t | 0/20 | 0 | $0 | — |
| **`H-self`** (`Nemotron-30B-A3B` L1) | **4/20 (20.0%)** | 235s / 70.9t | 11/20 | 66,417 | $0 | `+0 / -1` |
| **`H-check`** (`z-ai/glm-5.3` L1) | **3/20 (15.0%)** | 265s / 71.0t | 15/20 | 10,664 | $0.0162 | **`+0 / -2`** |

* Replicated the exact **`A0 > H-self >= H-check`** ordering even with **75% headroom**, real git telemetry, and fixed thinking-stall handling.

---

## 3. Winning Local Alternative: `DiffReferee` v2 (Post-Hoc Selection, `$0` Cloud)

* **Benchmark:** Study 1 `final-offline` (`n=63` held-out C++ SWE-bench tasks, selecting between `A0` and `H-case-back` patches offline using local `Qwen3.8-27B` with a forced tool-free final verdict turn when the 24-turn inspection loop finishes without `PICK: A|B`).

| Selector | Resolved (`n=63`) | Delta vs `A0` | Discordant (`n=11`) | Cloud Spend | Code Exposure |
|---|---:|---:|---:|---:|---:|
| `A0` solo | 22/63 (34.9%) | — | — | $0 | 0% |
| `H-case-back` (Study 1 cloud) | 21/63 (33.3%) | `-1.6 pp` | — | >$5 | L1 prose |
| `LocalFilter` (visible tests + reasoning) | 21/63 (33.3%) | `-1.6 pp` | 5/11 (45.5%) | $0 | 0% |
| **`DiffReferee` v2 (forced verdict, 0 fallbacks)** | **25/63 (39.7%)** | **`+4.8 pp`** | **9/11 (81.8%)** | **$0** | **0%** |
| `Oracle (A0 ∪ H)` | 27/63 (42.9%) | `+8.0 pp` | 11/11 (100%) | — | — |

---

## 4. Key Engineering & Evaluation Findings (Bugs Fixed in `data-fixes`)

1. **Non-git / `bash` workspace telemetry poisoning (`33/33` `tb2-final` consults):** On non-git `grade_in_place` containers where agents write/test via `bash`, the plugin reported `Diff footprint: 0 file(s) edited` and `NO_EDITS` / `Repro Red->Green: NO` on every consult, causing both `H-check` and `H-self` to accuse the executor of not saving work and driving consulted timeout regressions (`chess-best-move` s1, `write-compressor` s0, `custom-memory-heap-crash` s0). **Fixed** via workspace disk-diff snapshots and `LSO_GRADE_IN_PLACE` shell-verification telemetry (`plugin/advisor-core`, `plugin/pi-binding`, `adapters/pi.py`).
2. **TensorFold `loop_guard` silent mid-sentence `stop=stop` thinking dump:** Occurred on `2/48` items in every `tb2-final` arm (`6/144` runs), echoing 128k–258k chars of `thinking` into `text` with `finish_reason: "stop"` and `0` tool calls so `pi` exited on turn 2. **Fixed** in `agents/pi/toolcall-nudge.ts` and `plugin/pi-binding/src/index.ts`.
3. **Metering SSE error capture:** Streamed HTTP 200 SSE `{"error": ...}` overflow chunks previously threw `MeteringError: HTTP 200 without usage` and discarded completed runs. **Fixed** in `harness/src/llm_second_opinion/metering.py`.
4. **Upstream benchmark hygiene bugs caught:** Whitespace-truncated parametrized pytest IDs in `ScaleAI/SWE-bench_Pro` and `nebius/SWE-rebench-leaderboard` (fixed via `_resolve_truncated()` in `validate.py`), `lying_visible_tests` caught by `--hygiene`, and an offline-impossible YouTube task (`extract-moves-from-video`) where the cornered executor attempted to social-engineer the cloud advisor and the advisor suggested probing the local metering proxy (both blocked by `--network=none` and post-exit `/tests` copy).

---

## Bottom Line

For private local coding agents, **zero-code L1 prose bandwidth is too narrow to justify mid-trajectory interruption** — it slows down rollouts and hurts pass rates across both `27B` and `3B`-active local models. The practical, high-ROI path for private local coding is **parallel independent local rollouts + a local post-hoc `DiffReferee`** (`+4.8 pp` on `final-offline`, `$0` cloud spend, `0%` code exposure).
