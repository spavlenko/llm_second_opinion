# Study 3 builder files

One directory per AtCoder task, written by Claude for Study 3 (see `docs/plan-v3.md`):

- `brute.py`: brute force for small inputs;
- `gen.py`: test generator, `python gen.py KIND SEED` with KIND in small, random, edge, max
  (uses `../genlib.py`);
- `ref.cpp` / `ref.source`: only where the editorial has no code and the builder wrote the
  reference. Editorial references are fetched again by `editorial.py`, since AtCoder owns them;
- `DROPPED`: the reason a problem was left out.

Statements and generated tests aren't here: they live in the gitignored `runs/tasks/atcoder-v3/`.
To rebuild, run `scrape.py` and `editorial.py`, copy each directory's files into
`runs/tasks/atcoder-v3/<task>/`, then run `hidden.py` and `build_v3.py`.
