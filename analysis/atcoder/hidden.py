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

INSIDE = r'''
import json, pathlib, resource, subprocess, sys, time, shutil
T = pathlib.Path("/t"); SMALL_CHECKS, PLAN = %d, %r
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

ref, brute = build("ref"), build("brute")
def gen(kind, seed):
    rc, out, _, err = run(["python3", str(T / "gen.py"), kind, str(seed)], "")
    if rc:
        fail(f"gen {kind} {seed}", log=err)
    return out

for f in sorted((T / "samples").glob("*.in")):
    rc, out, dt, err = run(ref, f.read_text())
    want = (T / "samples" / (f.stem + ".out")).read_text()
    if rc or norm(out) != norm(want):
        fail("ref on sample", sample=f.stem, got=out[:300], want=want[:300], err=err)

for s in range(SMALL_CHECKS):
    inp = gen("small", s)
    rc1, o1, _, e1 = run(ref, inp)
    rc2, o2, _, e2 = run(brute, inp)
    if rc1 or rc2 or norm(o1) != norm(o2):
        fail("ref vs brute", seed=s, input=inp[:500], ref=o1[:300], brute=o2[:300], err=(e1 or e2))

H = T / "hidden"
shutil.rmtree(H, ignore_errors=True); H.mkdir()
tests, n, worst = [], 0, 0.0
for f in sorted((T / "samples").glob("*.in")):
    tests.append(("sample", f.read_text()))
for kind, k in PLAN:
    for s in range(k):
        tests.append((kind, gen(kind, 1000 + s)))
kinds = {}
for kind, inp in tests:
    n += 1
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
distinct = len({inp for _, inp in tests})
print(json.dumps({"ok": True, "tests": n, "distinct_inputs": distinct, "kinds": kinds,
                  "small_checks": SMALL_CHECKS, "ref_worst_s": round(worst, 2), "limit_s": tl,
                  "max_input_bytes": max(len(i) for _, i in tests)}))
''' % (SMALL_CHECKS, PLAN)


def validate(d: pathlib.Path) -> dict:
    need = [d / "gen.py"]
    if not any((d / f"ref.{e}").exists() for e in ("cpp", "py")):
        return {"ok": False, "stage": "no reference"}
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
    out["reference"] = (d / "ref.source").read_text().strip() if (d / "ref.source").exists() else "?"
    (d / "validation.json").write_text(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(p.name for p in ROOT.iterdir() if (p / "gen.py").exists())
    for name in names:
        res = validate(ROOT / name)
        tag = "OK  " if res["ok"] else "FAIL"
        detail = {k: v for k, v in res.items() if k not in ("ok", "reference")}
        print(tag, name, json.dumps(detail)[:400])
