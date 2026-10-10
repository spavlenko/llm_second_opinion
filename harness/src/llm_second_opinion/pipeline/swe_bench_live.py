"""Import SWE-bench-Live instances (Python, pytest) from Hugging Face at a pinned revision."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from llm_second_opinion.pipeline.candidates import Candidate, CandidateSet
from llm_second_opinion.pipeline.multi_swe_bench import Dataset, _fetch

LIVE = Dataset(
    "SWE-bench-Live/SWE-bench-Live",
    "b51a86422e10cfd403beb4773e5a2947953e36ec",
    {"python": ("data/full-00000-of-00002.parquet", "data/full-00001-of-00002.parquet")},
    {
        "data/full-00000-of-00002.parquet": (
            "9371afaef65bb6e21417fb76e5cbd89a5bc5241e197db3ead4eb0353007e740c"
        ),
        "data/full-00001-of-00002.parquet": (
            "12e4956a1761efaeb121afe13a5371d8d439a7708b4638397d0b3d6cce1e8407"
        ),
    },
)


def import_live(cache: Path, instances: set[str] | None = None) -> CandidateSet:
    candidates = [
        to_candidate(row)
        for row in _rows(cache)
        if instances is None or row["instance_id"] in instances
    ]
    if instances:
        missing = instances - {c.id for c in candidates}
        if missing:
            raise ValueError(f"not in {LIVE.hf_repo}: {', '.join(sorted(missing))}")
    return CandidateSet(source=LIVE.source("python"), candidates=candidates)


def to_candidate(row: dict) -> Candidate:
    """One dataset row. The hints (issue comments) are left out, as in SWE-bench's default
    setting: later comments often describe the fix."""
    return Candidate(
        id=row["instance_id"],
        repo=row["repo"],
        number=int(row["pull_number"]),
        base_commit=row["base_commit"],
        problem_statement=row["problem_statement"].replace("\r\n", "\n"),
        test_patch=row["test_patch"],
        gold_patch=row["patch"],
        fail_to_pass=sorted(row["FAIL_TO_PASS"]),
        pass_to_pass=sorted(row["PASS_TO_PASS"]),
        difficulty=f"{row['difficulty']['lines']} lines" if row.get("difficulty") else None,
    )


def _rows(cache: Path) -> Iterator[dict]:
    import pyarrow.parquet as pq

    for name in LIVE.files["python"]:
        yield from pq.read_table(_fetch(LIVE, name, cache)).to_pylist()
