"""Shared helpers for Study 3 test generators (copied next to each gen.py by hidden.py)."""

import random
import sys

KIND, SEED = sys.argv[1], int(sys.argv[2])
R = random.Random(f"{KIND}-{SEED}")
SHAPES = ["random", "path", "star", "caterpillar", "broom", "binary", "deep"]


def tree_parents(n: int, shape: str) -> list[tuple[int, int]]:
    """Edges (u, v), 0-based, of an n-vertex tree of the given shape, before relabelling."""
    e = []
    for i in range(1, n):
        if shape == "path":
            p = i - 1
        elif shape == "star":
            p = 0
        elif shape == "caterpillar":
            p = i - 1 if i % 2 else max(0, i - 2)
        elif shape == "broom":
            p = i - 1 if i < n // 2 else n // 2 - 1 if n // 2 >= 1 else 0
        elif shape == "binary":
            p = (i - 1) // 2
        elif shape == "deep":
            p = max(0, i - R.randint(1, 3))
        else:
            p = R.randrange(i)
        e.append((p, i))
    return e


def tree(n: int, shape: str | None = None, sort_pair: bool = False) -> list[tuple[int, int]]:
    """1-based shuffled, relabelled edges of a random tree of `shape` (random if None)."""
    shape = shape or R.choice(SHAPES)
    perm = list(range(1, n + 1))
    R.shuffle(perm)
    out = []
    for u, v in tree_parents(n, shape):
        a, b = perm[u], perm[v]
        if R.random() < 0.5:
            a, b = b, a
        if sort_pair and a > b:
            a, b = b, a
        out.append((a, b))
    R.shuffle(out)
    return out


def emit(*lines) -> None:
    sys.stdout.write("\n".join(" ".join(map(str, x)) if isinstance(x, (list, tuple)) else str(x)
                               for x in lines) + "\n")
