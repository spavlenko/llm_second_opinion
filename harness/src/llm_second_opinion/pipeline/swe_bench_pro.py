"""Import ScaleAI/SWE-bench_Pro (Python, pytest) from Hugging Face at a pinned revision.

Each instance carries explicit `requirements` and `interface` sections, which are appended to
`problem_statement` just as ScaleAI's official evaluation harness presents them.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path

from llm_second_opinion.pipeline.candidates import Candidate, CandidateSet
from llm_second_opinion.pipeline.multi_swe_bench import Dataset, _fetch

SWE_BENCH_PRO = Dataset(
    "ScaleAI/SWE-bench_Pro",
    "2d52cb3df914a3fcf80c7f66738b3a88ae37fc50",
    {"python": ("data/default/test-00000-of-00001.parquet",)},
    {
        "data/default/test-00000-of-00001.parquet": (
            "1067f72c1f43bbc578276888625db3b836cebb535546c9eaf824c5d5dd104a7f"
        ),
    },
)

_HASH_PREFIX = re.compile(r"([0-9a-f]{8,40})")


def import_swebench_pro(
    cache: Path,
    instances: set[str] | None = None,
    *,
    language: str = "python",
) -> CandidateSet:
    candidates = [
        to_candidate(row)
        for row in _rows(cache)
        if str(row.get("repo_language") or "").lower() == language.lower()
    ]
    if instances:
        candidates = [c for c in candidates if c.id in instances]
        missing = instances - {c.id for c in candidates}
        if missing:
            raise ValueError(f"not in {SWE_BENCH_PRO.hf_repo}: {', '.join(sorted(missing))}")
    return CandidateSet(source=SWE_BENCH_PRO.source(language), candidates=candidates)


def _short_id(repo: str, base_commit: str, instance_id: str) -> str:
    slug = repo.replace("/", "__")
    m = _HASH_PREFIX.search(base_commit) or _HASH_PREFIX.search(instance_id)
    h = m.group(1)[:8] if m else instance_id[-8:]
    return f"{slug}-{h}"


def _parse_list(val: object) -> list[str]:
    if isinstance(val, list):
        return [str(x) for x in val]
    if isinstance(val, str) and val.strip():
        try:
            parsed = json.loads(val)
            if isinstance(parsed, list):
                return [str(x) for x in parsed]
        except ValueError:
            pass
    return []


def to_candidate(row: dict) -> Candidate:
    repo = str(row["repo"])
    base_commit = str(row["base_commit"])
    iid = _short_id(repo, base_commit, str(row["instance_id"]))
    parts = [str(row["problem_statement"]).replace("\r\n", "\n").strip()]
    req = str(row.get("requirements") or "").replace("\r\n", "\n").strip()
    if req:
        parts.append(f"## Requirements\n\n{req}")
    iface = str(row.get("interface") or "").replace("\r\n", "\n").strip()
    if iface and not iface.lower().startswith("no new interfaces"):
        parts.append(f"## Interface\n\n{iface}")
    f2p = _parse_list(row.get("fail_to_pass"))
    p2p = _parse_list(row.get("pass_to_pass"))
    hard = bool(row.get("hard"))
    return Candidate(
        id=iid,
        repo=repo,
        number=0,
        base_commit=base_commit,
        problem_statement="\n\n".join(parts) + "\n",
        test_patch=str(row["test_patch"]),
        gold_patch=str(row["patch"]),
        fail_to_pass=sorted(f2p),
        pass_to_pass=sorted(p2p),
        difficulty="hard" if hard else "standard",
    )


def _rows(cache: Path) -> Iterator[dict]:
    import pyarrow.parquet as pq

    for name in SWE_BENCH_PRO.files["python"]:
        yield from pq.read_table(_fetch(SWE_BENCH_PRO, name, cache)).to_pylist()
