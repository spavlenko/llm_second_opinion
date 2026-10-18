# Hand labels (one coder, not blind, 2026-10-11)

- `consults.csv`: every advisor answer in the H-case-back runs of `final-offline` (seed 0),
  `holdout-offline` and `live-smoke`, in ledger order (task, seed, then consult order).
  Labels: `C` confirm, `K` check (evidence gap, extra test, "not done"), `P_p` change of plan
  from the advisor's prior or the issue text, `R` change of plan from upstream recall, `P_e`
  change of plan from the executor's local evidence, `E` empty answer.
- `discordant.csv`: the 27 pairs that only one arm resolved, by mechanism, read from the
  transcripts, patches and grade logs.
