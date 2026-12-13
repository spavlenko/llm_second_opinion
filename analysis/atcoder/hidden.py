"""Build and validate the hidden tests of Study 3 AtCoder tasks (docs/plan-v3.md).

Each task dir under ATCODER_ROOT (default runs/tasks/atcoder-v3) holds PROBLEM.md, limits,
samples/, a reference (ref.cpp, or ref.py run under PyPy: the editorial's, or the builder's if ref.source says
so), and the builder's brute.py (or brute.cpp) and gen.py. `python3 gen.py KIND SEED` prints one
input; KIND is small (tiny, brute-force sized), random (medium), edge (seed picks the edge case)
or max (maximum size from the constraints).

Validation, inside the atcoder:3 image so it matches the grader:
  1. the reference passes every sample;
  2. reference and brute force agree on SMALL_CHECKS small inputs (seeds 0..);
  3. tests = samples + 8 small + 6 random + 4 edge + 6 max, expected outputs from the reference;
  4. the reference runs every test within the time limit (1x, the grader allows 2x).
Writes hidden/ (NN.in, NN.out, limits) and validation.json. A task that fails is reported, not
written.

No-reference mode (Study 3 ARC set, when the task dir has no ref.*): the brute force is the only
judge. It must reproduce every sample; tests = samples + 10 small + 8 medium (KIND medium: as
large as the brute force can still solve) with expected outputs from the brute force, then
4 edge + 6 max. An edge or max test gets an expected output only if the brute force finishes in
BRUTE_BIG_S seconds; otherwise it is written without NN.out and is a speed test: the grader
passes it if the solution exits cleanly within 2x the time limit and prints something.

    python analysis/atcoder/hidden.py [task ...]
"""

import json
import os
import shutil
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2] / os.environ.get(
    "ATCODER_ROOT", "runs/tasks/atcoder-v3"
)
IMAGE = "llm-second-opinion/atcoder:3"
SMALL_CHECKS = 300
PLAN = [("small", 8), ("random", 6), ("edge", 4), ("max", 6)]
PLAN_NOREF = [("small", 10), ("medium", 8), ("edge", 4), ("max", 6)]
BRUTE_BIG_S = 20

INSIDE = r'''
import json, pathlib, resource, subprocess, sys, time, shutil
T = pathlib.Path("/t"); SMALL_CHECKS, PLAN, PLAN_NOREF, BRUTE_BIG_S = %d, %r, %r, %d
NOREF = not any((T / f"ref.{e}").exists() for e in ("cpp", "py"))
tl = float((T / "limits").read_text().split()[0])
res = {"ok": False}

def build(stem):
    if (T / f"{stem}.cpp").exists():
        r = subprocess.run(["g++", "-std=gnu++23", "-O2", "-o", f"/tmp/{stem}", str(T / f"{stem}.cpp")],
                           capture_output=True, text=True)
        if r.returncode:
            fail(f"build {stem}", log=r.stderr[-1500:])
        return [f"/tmp/{stem}"]
    return ["pypy3", str(T / f"{stem}.py")]

def run(cmd, inp, timeout=60):
    t0 = time.monotonic()
    r = subprocess.run(cmd, input=inp, capture_output=True, text=True, timeout=timeout,
                       preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_STACK, (-1, -1)))
    return r.returncode, r.stdout, time.monotonic() - t0, r.stderr[-500:]

def norm(s):
    return s.split()

def fail(stage, **kw):
    print(json.dumps({"ok": False, "stage": stage, **kw})); sys.exit(0)

brute = build("brute")
ref = brute if NOREF else build("ref")
def gen(kind, seed):
    rc, out, _, err = run(["python3", str(T / "gen.py"), kind, str(seed)], "")
    if rc:
        fail(f"gen {kind} {seed}", log=err)
    return out

samples_checked = 0
# checks/ (optional): single cases cut from multi-case samples, with AtCoder's own answers, for
# a brute force that cannot finish a whole sample.
for f in sorted((T / "samples").glob("*.in")) + sorted((T / "checks").glob("*.in")):
    try:
        rc, out, dt, err = run(ref, f.read_text(), timeout=BRUTE_BIG_S * 3 if NOREF else 60)
    except subprocess.TimeoutExpired:
        if NOREF:
            continue  # sample too big for the brute force; its official output is still a test
        raise
    want = (f.parent / (f.stem + ".out")).read_text()
    if rc or norm(out) != norm(want):
        fail("ref on sample", sample=f.stem, got=out[:300], want=want[:300], err=err)
    samples_checked += 1
if NOREF and samples_checked == 0:
    fail("brute force solved no sample")

for s in range(0 if NOREF else SMALL_CHECKS):
    inp = gen("small", s)
    rc1, o1, _, e1 = run(ref, inp)
    rc2, o2, _, e2 = run(brute, inp)
    if rc1 or rc2 or norm(o1) != norm(o2):
        fail("ref vs brute", seed=s, input=inp[:500], ref=o1[:300], brute=o2[:300], err=(e1 or e2))

H = T / "hidden"
shutil.rmtree(H, ignore_errors=True); H.mkdir()
tests, n, worst = [], 0, 0.0
for f in sorted((T / "samples").glob("*.in")):
    tests.append(("sample", f.read_text(), (T / "samples" / (f.stem + ".out")).read_text()))
for kind, k in (PLAN_NOREF if NOREF else PLAN):
    for s in range(k):
        tests.append((kind, gen(kind, 1000 + s), None))
kinds = {}
for kind, inp, official in tests:
    n += 1
    if official is not None:  # samples keep AtCoder's own expected output
        (H / f"{n:02d}.in").write_text(inp); (H / f"{n:02d}.out").write_text(official)
        kinds[kind] = kinds.get(kind, 0) + 1
        continue
    if NOREF:
        # The brute force judges; big tests it cannot finish become speed tests (no .out).
        big = kind in ("edge", "max")
        try:
            rc, out, dt, err = run(brute, inp, timeout=BRUTE_BIG_S if big else 600)
        except subprocess.TimeoutExpired:
            if not big:
                fail("brute timeout", test=n, kind=kind)
            rc, out = None, None
        if rc:
            fail("brute crashed", test=n, kind=kind, err=err)
        (H / f"{n:02d}.in").write_text(inp)
        if out is not None:
            (H / f"{n:02d}.out").write_text(out)
            worst = max(worst, dt)
        tag = kind if out is not None else kind + " (speed only)"
        kinds[tag] = kinds.get(tag, 0) + 1
        continue
    try:
        rc, out, dt, err = run(ref, inp, timeout=max(10, 5 * tl))
    except subprocess.TimeoutExpired:
        fail("ref timeout", test=n, kind=kind)
    if rc:
        fail("ref crashed", test=n, kind=kind, err=err)
    if dt > tl:
        fail("ref over time limit", test=n, kind=kind, seconds=round(dt, 2), limit=tl)
    worst = max(worst, dt)
    (H / f"{n:02d}.in").write_text(inp)
    (H / f"{n:02d}.out").write_text(out)
    kinds[kind] = kinds.get(kind, 0) + 1
shutil.copy(T / "limits", H / "limits")
distinct = len({inp for _, inp, _ in tests})
print(json.dumps({"ok": True, "mode": "brute only" if NOREF else "reference", "tests": n, "distinct_inputs": distinct, "kinds": kinds,
                  "small_checks": 0 if NOREF else SMALL_CHECKS, "ref_worst_s": round(worst, 2), "limit_s": tl,
                  "max_input_bytes": max(len(i) for _, i, _ in tests),
                  "samples_checked": samples_checked}))
''' % (SMALL_CHECKS, PLAN, PLAN_NOREF, BRUTE_BIG_S)


def validate(d: pathlib.Path) -> dict:
    need = [d / "gen.py"]
    if not any((d / f"brute.{e}").exists() for e in ("cpp", "py")):
        return {"ok": False, "stage": "no brute force"}
    if not all(p.exists() for p in need):
        return {"ok": False, "stage": "no generator"}
    shutil.copy(pathlib.Path(__file__).with_name("genlib.py"), d / "genlib.py")
    r = subprocess.run(
        ["docker", "run", "--rm", "-i", "--network=none", "-v", f"{d}:/t", IMAGE, "python3", "-"],
        input=INSIDE, capture_output=True, text=True, timeout=3600,
    )
    try:
        out = json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        out = {"ok": False, "stage": "validator crashed", "log": (r.stdout + r.stderr)[-1500:]}
    out["reference"] = (d / "ref.source").read_text().strip() if (d / "ref.source").exists() else "none (brute force only)"
    (d / "validation.json").write_text(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(p.name for p in ROOT.iterdir() if (p / "gen.py").exists())
    for name in names:
        res = validate(ROOT / name)
        tag = "OK  " if res["ok"] else "FAIL"
        detail = {k: v for k, v in res.items() if k not in ("ok", "reference")}
        print(tag, name, json.dumps(detail)[:400])
