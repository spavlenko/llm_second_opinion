# Data archive

`lso-runs-2026-10-18.tar.gz` (96 MB, 9,921 files), SHA-256
`9b0019c3ee609962f80e2e20fd5f4e0f327712f029d2b2a5d9476b2cca046640`. Not in git (`runs/` is
ignored); published separately.

- Runs: `final-offline`, `holdout-offline`, `holdout-offline-t120`, `interface-given`,
  `live-smoke`, `facts-dev`, `gold-offline-test`: the ledger and every attempt's files
  (prompt, pi transcript, events and briefs, advice, model requests and usage, patch, grade log).
- `atcoder-pilot`: the ledger, patches and grades only. The statements belong to AtCoder and
  are left out; `analysis/atcoder/` rebuilds the tasks (scraper, image, grader).
- Left out: the console logs (`run.log`), which held a session header value.
- Study 2 runs (`tb2-dev`, `tb2-final`, `tb2-final-self`, `shootout-v2*`, `py2026-*`,
  `swebench-pro-dev`, `studio-check`, and `final-offline/diff-referee`) are not in this archive
  yet; they are on the laptop under `runs/`.
- Secrets audit (2026-10-18): no `.env` value in the archive, in the tracked files, or in the
  git history.

Rebuild the results from the archive:

```sh
mkdir -p /tmp/lso && tar -xzf lso-runs-2026-10-18.tar.gz -C /tmp/lso
LSO_RUNS=/tmp/lso harness/.venv/bin/python analysis/results.py   # gives docs/results-final.md
```
