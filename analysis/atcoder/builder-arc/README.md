# Study 3 ARC set: builder files

Brute forces, test generators and input checkers for AtCoder ARC228–234 B–D. These are ours.
The statements, samples, editorial code and generated tests belong to AtCoder and stay in the
gitignored `runs/tasks/atcoder-arc/`.

The set has no reference solutions except the three official editorial codes (arc229_b,
arc229_c, arc234_b). Everywhere else the brute force is the only judge:

- it must reproduce the official samples (`checks/`, cut from multi-case samples, for arc233_b);
- small and medium tests get expected outputs from it;
- edge and max tests get one only if it finishes in 20 s; otherwise they are speed tests (no
  `.out`): the grader passes them if the solution exits cleanly within 2x the time limit and
  prints something. `check.py` asserts every input is within the constraints, since a speed test
  can't tell a bad input from a bad solution.

Dropped: arc228_d, arc231_b, arc233_d, arc230_b (several valid answers; we have no checker).
Not scraped: arc231_d, arc234_c (interactive).

Rebuild (from the repo root):

```sh
ATCODER_ROOT=runs/tasks/atcoder-arc harness/.venv/bin/python analysis/atcoder/scrape.py \
  arc228,arc229,arc230,arc231,arc232,arc233,arc234 bcd
ATCODER_ROOT=runs/tasks/atcoder-arc harness/.venv/bin/python analysis/atcoder/editorial.py
# copy each builder-arc/<task>/* into runs/tasks/atcoder-arc/<task>/; for arc233_b also cut
# runs/tasks/atcoder-arc/arc233_b/checks/ from samples/1 (one case per file); delete
# ref.missing files; then:
ATCODER_ROOT=runs/tasks/atcoder-arc harness/.venv/bin/python analysis/atcoder/hidden.py
for t in runs/tasks/atcoder-arc/arc*/hidden; do for f in $t/*.in; do python3 ${t%/hidden}/check.py < $f; done; done
ATCODER_ROOT=$PWD/runs/tasks/atcoder-arc VERSION=atcoder-arc N_DEV=99 harness/.venv/bin/python analysis/atcoder/build_v3.py
```
