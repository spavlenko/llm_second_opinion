# Study 3 plan: the advisor writes tests, not code

Drafted 2026-12-13. Status: phase 0 gate **failed** (2026-12-13): A0 solved 12/15, and none of its 3 failures
passed the samples. See "Gate result" below.

## Why

Studies 1 and 2 found no gain from a code-free advisor consulted mid-run. Labelling the
discordant pairs showed one pattern: the advisor wins when it *checks* (it caught a real error
in 7 of its 15 wins) and loses when it *chooses* a design without seeing the code (6 of its 12
losses). Study 3 gives the advisor only the checking job, on tasks where checking is the whole
game: algorithm implementation, where a solution that passes the samples often fails on an edge
case, an overflow or a time limit.

The advisor never sees the executor's code. It sees the problem statement, which is public, and
proposes tests. The executor runs them locally and decides what to do with the results.

## Tasks

- **Source:** AtCoder ABC problems E–G (and ARC A–C if ABC leaves too little headroom) from
  contests after both models' training cutoffs, starting at ABC472. Problems with several valid
  outputs (special judge) are dropped, as in the October pilot (`analysis/atcoder/`).
- **Hidden tests, built here.** AtCoder has suspended publishing its test data, so each problem
  gets its own hidden test set:
  - reference solution: the official editorial's implementation, used verbatim;
  - a brute-force solution for small inputs and a generator (random small, edge, maximum-size,
    and adversarial cases), written by a builder model that is neither the advisor nor the
    executor, so the hidden tests don't share either one's habits (see Builder);
  - validation, all mechanical: the reference passes the samples; reference and brute force
    agree on at least 300 random small inputs; the reference runs every test within the time
    limit; at least 25 tests per problem, at least 3 of them at maximum size.
  - A problem that fails validation is dropped, with the reason recorded.
- **Grading:** the solution must pass every hidden test within 2× the time limit (same as the
  pilot). The executor sees only the samples.
- AtCoder owns the statements. As in October, task data stays out of git and out of the
  archive; the scripts rebuild it.

## Task set as built (2026-12-13)

- 51 ABC472–488 E–G problems scraped (`scrape.py`); 42 validated, 9 dropped:
  - special judge: 472_e, 472_f, 474_g, 475_g, 478_e;
  - no confident reference (no editorial code, and the builder couldn't write one it trusted):
    478_g, 482_g, 483_g;
  - wrong reference: 479_f (the builder's formula disagreed with the brute force).
- **References: 21 from the editorial, 21 builder-written.** The plan wanted the editorial's
  code verbatim, but 21 editorials have no code. For those the builder wrote the reference,
  and it counts only after it passes the samples and agrees with the independent brute force on
  300 small inputs. `ref.source` in each task dir says which.
- **Selection bias.** The four problems dropped for lack of a trusted reference are all F/G and
  among the hardest. The set leans slightly easier than ABC E–G as a whole. This is fine for
  measuring whether tests help, but the headroom number shouldn't be read as "ABC E–G".
- Validation per problem: samples plus 8 small, 6 random, 4 edge and 6 maximum-size tests
  (25–28 tests); the reference's slowest test ran within 1× the time limit (the grader allows 2×).
- Judge environment as AtCoder: g++ 14 with `-std=gnu++23`, the AtCoder Library, PyPy with the
  pure-Python ACL for Python references, unlimited stack (`Dockerfile.v3`).
- Split (`build_v3.py`, seeded shuffle stratified by letter, fixed before any run): 15 `dev`
  (5 E, 5 F, 5 G) and 27 `test`. 27 is below the planned ~40; ARC problems can be added to
  `test` before it is frozen if phase 2 goes ahead.
- Rebuild: `scrape.py` → `editorial.py` → builder files → `hidden.py` → `build_v3.py`.
  Gate config: `experiments/atcoder-v3-gate.yaml`.

## Phase 0: headroom gate

A0 (Qwen 27B alone) on 15 `dev` problems, 1 seed. Go if A0 passes the hidden tests on 20–70%
of them, and if at least a third of the failures pass the samples (so tests could help).
Otherwise move to harder problems (ARC) before going on.

### Gate result (2026-12-13)

- A0 12/15 (80%; rule 20–70%). The three failures (477_g, 481_g, 485_f) wrote no solution:
  two ran out of wall time while reasoning (~178k reasoning tokens in 4–5 calls), one hit the
  context limit. 0 of 3 failures passed the samples (rule: at least a third).
- The October pilot's A0 solutions, graded on the new hidden tests: 13 of the 14 that pass the
  samples pass every hidden test; only abc475_e fails (time limit).
- Reading: on ABC E–G, Qwen 27B's wrong-but-plausible solution, the case tests are meant to
  catch, is rare (about 1 in 15). Its failures are "no solution", which an advisor that only
  writes tests can't help. Per the plan, the next step would be harder problems (ARC), but
  harder problems may just make the "no solution" failure more common.

### Second try: ARC (2026-12-13)

- 15 problems from ARC228–234 B–D (`analysis/atcoder/builder-arc/README.md`). All in `dev` for
  the gate; a confirmatory test split will need more problems (ARC235 onwards).
- No reference solutions except 3 editorial codes: each test is judged by the brute force, and
  max-size tests are speed-only (pass = clean exit within 2x the limit). The grader can miss a
  wrong answer that only shows at large sizes; that is a known gap.
- Gate: `experiments/atcoder-arc-gate.yaml`, the same rule as before (20–70% solved; at least a
  third of failures pass the samples).

## Phase 1: offline test power (cheap, no agent runs)

Before running any agent arm, measure whether the advisor's tests can catch real bugs at all.

- Take every A0 solution from phase 0 (and from the pilot, re-graded) that passes the samples.
- Ask each test writer, from the statement alone, for up to 8 tests: small inputs with the
  expected output, and maximum-size inputs described in prose for timing.
- Run each test against the reference (which gives the true expected output) and against the
  A0 solution.
- Test writers: GLM-5.3 (cloud advisor), Qwen 27B (the executor as its own test writer), and a
  fixed checklist (minimum, maximum, all-equal, random) as the no-model floor.
- Measures: **catch rate** (share of hidden-test-failing solutions that some suggested test
  exposes), **false alarm rate** (share of suggested expected outputs that are wrong, checked
  against the reference), and the same split by failure type (wrong answer, time limit,
  runtime error).

If GLM's catch rate isn't above Qwen's, the agent study isn't worth running.

## Phase 2: agent study

Arms, all with Qwen 27B as the executor:

- **A0:** alone, as before.
- **H-tests:** one consult when the executor first passes the samples and is about to finish. The
  executor sends the advisor the statement, a prose summary of its approach and complexity, and
  what it has tested. No code. The advisor returns up to 8 tests in the phase 1 format and
  nothing else: no approach, no hint about the fix. The executor is told that the expected
  outputs are unverified and to check any disagreement with a brute force before changing a
  solution. A second consult is allowed if a suggested test fails.
- **H-self-tests:** the same protocol with Qwen 27B as the test writer, to separate "being asked
  for tests" from "a stronger model's tests".

Dev pilot first (15 problems × 2 seeds), then a pre-registered `test` split (about 40 problems
× 2 seeds). Primary comparisons: H-tests against A0 and against H-self-tests, paired by problem
and seed, McNemar and bootstrap 95% CI. Secondary: catch rate in the agent runs, how many
correct solutions were broken by a wrong expected output.

## What it costs

- Builder model for generators and brute forces: about 60 problems, one-off.
- GLM-5.3: a few thousand tokens per consult, well under a dollar per run.
- Studio time: Qwen 27B, roughly 20–40 minutes per problem attempt.

## Builder

Decided 2026-12-13: Claude (Opus 5.5, in the Claude Code sessions that run this study) writes
the brute forces and generators by hand, in batches. It is neither the advisor nor the
executor, and it costs no API spend. Every test set still has to pass the mechanical validation
above, so a wrong brute force or a weak generator shows up as a dropped problem, not a bad test.
