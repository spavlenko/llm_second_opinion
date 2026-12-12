#!/bin/sh
# Generic Python environment installer for SWE-rebench 2026 task images.
# Prefers uv.lock if present; otherwise installs pyproject.toml/setup.py + test extras
# pinned to BASE_DATE via uv --exclude-newer. Always ensures pytest is installed.
set -eu

BASE_DATE="${1:-}"
EXCL=""
if [ -n "$BASE_DATE" ]; then
  EXCL="--exclude-newer $BASE_DATE"
fi

uv venv /opt/venv --python 3.12
export VIRTUAL_ENV=/opt/venv
export PATH="/opt/venv/bin:$PATH"

installed=0
if [ -f uv.lock ]; then
  if uv sync --frozen --all-extras --all-groups --no-cache 2>&1; then
    installed=1
  elif uv sync --frozen --all-extras --no-cache 2>&1; then
    installed=1
  elif uv sync --frozen --no-cache 2>&1; then
    installed=1
  fi
fi

if [ "$installed" -eq 0 ] && [ -f pyproject.toml ]; then
  EXTRAS=$(python3 - <<'PY'
import tomllib
from pathlib import Path
try:
    data = tomllib.loads(Path("pyproject.toml").read_text())
except Exception:
    data = {}
opt = (data.get("project") or {}).get("optional-dependencies") or {}
want = [k for k in ("test", "tests", "testing", "dev", "check") if k in opt]
print(",".join(want))
PY
)
  if [ -n "$EXTRAS" ]; then
    # shellcheck disable=SC2086
    if uv pip install --python /opt/venv/bin/python --no-cache $EXCL -e ".[$EXTRAS]" pytest 2>&1; then
      installed=1
    fi
  fi
  # Also install PEP 735 [dependency-groups] test/dev if present
  GROUPS=$(python3 - <<'PY'
import tomllib
from pathlib import Path
try:
    data = tomllib.loads(Path("pyproject.toml").read_text())
except Exception:
    data = {}
dg = data.get("dependency-groups") or {}
deps = []
for k in ("test", "tests", "testing", "dev"):
    for item in dg.get(k) or []:
        if isinstance(item, str):
            deps.append(item)
print("\n".join(deps))
PY
)
  if [ "$installed" -eq 0 ]; then
    # shellcheck disable=SC2086
    if uv pip install --python /opt/venv/bin/python --no-cache $EXCL -e . pytest 2>&1; then
      installed=1
    fi
  fi
  if [ -n "$GROUPS" ]; then
    printf "%s\n" "$GROUPS" > /tmp/lso-dep-groups.txt
    # shellcheck disable=SC2086
    uv pip install --python /opt/venv/bin/python --no-cache $EXCL -r /tmp/lso-dep-groups.txt 2>&1 || true
    rm -f /tmp/lso-dep-groups.txt
  fi
fi

if [ "$installed" -eq 0 ]; then
  for req in requirements.txt requirements-dev.txt requirements-test.txt requirements/test.txt requirements/dev.txt; do
    if [ -f "$req" ]; then
      # shellcheck disable=SC2086
      uv pip install --python /opt/venv/bin/python --no-cache $EXCL -r "$req" 2>&1 || true
    fi
  done
  # shellcheck disable=SC2086
  uv pip install --python /opt/venv/bin/python --no-cache $EXCL -e . pytest 2>&1
fi

if ! /opt/venv/bin/python -m pytest --version >/dev/null 2>&1; then
  # shellcheck disable=SC2086
  uv pip install --python /opt/venv/bin/python --no-cache $EXCL pytest 2>&1
fi

# Keep editable build metadata out of git status so grading patches stay clean.
mkdir -p /testbed/.git/info
printf "\n*.egg-info/\n__pycache__/\n.pytest_cache/\n" >> /testbed/.git/info/exclude
git status --porcelain
