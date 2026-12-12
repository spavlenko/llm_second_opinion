"""Import 2026 SWE-rebench-leaderboard instances (Python, pytest) from Hugging Face at a pinned
revision (`2026_01`, `2026_02`, `2026_03` — 215 post-2025 tasks)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from llm_second_opinion.pipeline.candidates import Candidate, CandidateSet
from llm_second_opinion.pipeline.multi_swe_bench import Dataset, _fetch

REBENCH_2026 = Dataset(
    "nebius/SWE-rebench-leaderboard",
    "34d5a58864acf91613740a09ec5d205228dcfa39",
    {
        "python": (
            "data/2026_01-00000-of-00001.parquet",
            "data/2026_02-00000-of-00001.parquet",
            "data/2026_03-00000-of-00001.parquet",
        )
    },
    {
        "data/2026_01-00000-of-00001.parquet": (
            "b34360fba386349e41e612e57147f5a183d7524fc7be9d48001f06b33d1d4f3b"
        ),
        "data/2026_02-00000-of-00001.parquet": (
            "0418d67761cf65f7a897de4a5d3fc21db803a0ca5dc3fae9ad8f569e2fb00a41"
        ),
        "data/2026_03-00000-of-00001.parquet": (
            "18e198ac18b3c25b307c0aa5d9b6e20d338886e186bf7c12addb759ad4165a61"
        ),
    },
)

_PR_NUM = re.compile(r"-(\d+)(?:_.*)?$")


def import_rebench_2026(cache: Path, instances: set[str] | None = None) -> CandidateSet:
    candidates = [
        to_candidate(row)
        for row in _rows(cache)
        if instances is None or row["instance_id"] in instances
    ]
    if instances:
        missing = instances - {c.id for c in candidates}
        if missing:
            raise ValueError(f"not in {REBENCH_2026.hf_repo}: {', '.join(sorted(missing))}")
    return CandidateSet(source=REBENCH_2026.source("python"), candidates=candidates)


def to_candidate(row: dict) -> Candidate:
    iid = str(row["instance_id"])
    m = _PR_NUM.search(iid)
    number = int(m.group(1)) if m else 0
    f2p = row.get("FAIL_TO_PASS") or []
    p2p = row.get("PASS_TO_PASS") or []
    return Candidate(
        id=iid,
        repo=str(row["repo"]),
        number=number,
        base_commit=str(row["base_commit"]),
        problem_statement=str(row["problem_statement"]).replace("\r\n", "\n"),
        test_patch=str(row["test_patch"]),
        gold_patch=str(row["patch"]),
        fail_to_pass=sorted(f2p),
        pass_to_pass=sorted(p2p),
        difficulty=str(row.get("created_at") or "") or None,
    )


def _rows(cache: Path) -> Iterator[dict]:
    import pyarrow.parquet as pq

    for name in REBENCH_2026.files["python"]:
        yield from pq.read_table(_fetch(REBENCH_2026, name, cache)).to_pylist()
