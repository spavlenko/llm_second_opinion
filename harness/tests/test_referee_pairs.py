import sqlite3
from pathlib import Path

from llm_second_opinion.referee import load_pairs

COLS = "arm, task, seed, attempt_dir, resolved, executor_reasoning_tokens, image_id, status"


def _ledger(exp_dir: Path, rows: list[tuple]) -> None:
    exp_dir.mkdir(parents=True)
    con = sqlite3.connect(exp_dir / "ledger.sqlite")
    con.execute(f"CREATE TABLE items ({COLS})")
    con.executemany(f"INSERT INTO items ({COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
    con.commit()
    con.close()
    for r in rows:
        d = exp_dir / r[3]
        d.mkdir(parents=True)
        (d / "patch.diff").write_text(f"patch {r[0]} {r[1]}\n")


def test_pairs_within_one_experiment(tmp_path: Path) -> None:
    exp = tmp_path / "e"
    _ledger(
        exp,
        [
            ("A0", "t1", 0, "A0/t1/s0", 1, 10, "img1", "done"),
            ("H", "t1", 0, "H/t1/s0", 0, 20, "img1", "done"),
            ("A0", "t2", 0, "A0/t2/s0", 0, 0, "img2", "done"),
            ("H", "t2", 0, "H/t2/s0", 1, 0, "img2", "failed"),
        ],
    )
    pairs = load_pairs(exp, "A0", "H")
    assert [(p.task, p.resolved_a, p.resolved_b) for p in pairs] == [("t1", True, False)]
    assert pairs[0].patch_b == "patch H t1\n"


def test_pairs_across_experiments(tmp_path: Path) -> None:
    a, b = tmp_path / "a", tmp_path / "b"
    _ledger(
        a,
        [
            ("A0", "t1", 0, "A0/t1/s0", 1, 0, "img1", "done"),
            ("A0", "t2", 0, "A0/t2/s0", 0, 0, "img2", "done"),
        ],
    )
    _ledger(b, [("A0b", "t2", 0, "A0b/t2/s0", 1, 5, "img2", "done")])
    pairs = load_pairs(a, "A0", "A0b", b)
    assert len(pairs) == 1
    p = pairs[0]
    assert (p.task, p.resolved_a, p.resolved_b, p.reasoning_b) == ("t2", False, True, 5)
    assert p.dir_b == b / "A0b/t2/s0"
    assert p.patch_b == "patch A0b t2\n"
