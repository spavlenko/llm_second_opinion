"""Summaries from the MLflow store for docs/mlflow.md (read only).

    MLFLOW_DISABLE_AGENT_HINT=1 harness/.venv/bin/python analysis/mlflow_summary.py

Needs the local server (scripts/mlflow-server.sh). MLflow keeps a child run per attempt and per
config hash, so paired numbers keep the counted hash and the last attempt per (task, seed).
"""

import collections
import statistics

from mlflow import MlflowClient

URI = "http://127.0.0.1:5050"
NOT_QWEN = {
    "toy-pi",
    "smoke-toy",
    "smoke-a0",
    "smoke-advisor",
    "mswe-smoke-gold",
    "gold-offline-test",
    "smoke-real",
}
FINAL = {
    "final-offline": ("dbe8993b53cefe8a", "623832ac3d1fc60e"),
    "holdout-offline": ("7d1a571e99766234", "bcc837710a626076"),
}
PAIRED = [
    "turns",
    "duration_s",
    "first_edit_turn",
    "max_context_tokens",
    "executor_completion_tokens",
]


def m(r, k):
    return r.data.metrics.get(k)


def med(rows, k):
    v = [m(r, k) for r in rows if m(r, k) is not None]
    return round(statistics.median(v), 1) if v else None


def main():
    c = MlflowClient(URI)
    items, traces, arms = [], 0, 0
    for e in c.search_experiments(max_results=500):
        for r in c.search_runs([e.experiment_id], max_results=50000):
            if "mlflow.parentRunId" in r.data.tags:
                items.append((e.name, r))
            else:
                arms += 1
        token = None
        while True:  # the server caps max_results at 500
            page = c.search_traces(
                locations=[e.experiment_id], max_results=500, page_token=token
            )
            traces += len(page)
            if not (token := page.token):
                break
    print(f"arm runs {arms}, item runs {len(items)}, traces {traces}")

    qwen = [
        r
        for x, r in items
        if x not in NOT_QWEN
        and not x.startswith("replay")
        and not r.data.tags["lso.arm"].startswith(("A4", "gold"))
    ]
    s = lambda k: sum(m(r, k) or 0 for r in qwen)
    print(f"Qwen item runs {len(qwen)}, agent hours {s('duration_s') / 3600:.1f}")
    print(
        f"executor prompt {s('executor_prompt_tokens') / 1e6:.0f}M, cached {s('executor_cached_tokens') / s('executor_prompt_tokens'):.1%}"
    )
    print(
        f"executor output {s('executor_completion_tokens') / 1e6:.1f}M, reasoning {s('executor_reasoning_tokens') / s('executor_completion_tokens'):.1%}"
    )
    tools = {
        t: s(f"tool_calls_{t}") for t in ["bash", "read", "edit", "write", "consult"]
    }
    print("tool calls", {t: f"{v / sum(tools.values()):.1%}" for t, v in tools.items()})
    print(
        "exits",
        collections.Counter(
            r.data.params.get("exit_reason") for r in qwen
        ).most_common(),
    )
    print("compactions > 0:", sum(1 for r in qwen if (m(r, "compactions") or 0) > 0))

    a0 = [
        r
        for x, r in items
        if r.data.tags["lso.arm"] == "A0"
        and x not in NOT_QWEN | {"atcoder-pilot", "live-smoke"}
    ]
    for label, keep in [("A0 resolved", 1), ("A0 failed", 0)]:
        rows = [r for r in a0 if m(r, "resolved") == keep]
        print(label, len(rows), {k: med(rows, k) for k in PAIRED})

    for name, hashes in FINAL.items():
        runs = sorted(
            (r for x, r in items if x == name), key=lambda r: r.info.start_time
        )
        arm = [
            {
                (r.data.params["task"], r.data.params["seed"]): r
                for r in runs
                if r.data.tags["lso.config_hash"] == h
            }
            for h in hashes
        ]
        keys = arm[0].keys() & arm[1].keys()
        for label, a in zip(["A0", "H"], arm, strict=True):
            rows = [a[k] for k in keys]
            print(
                name,
                label,
                len(rows),
                "resolved",
                sum(m(r, "resolved") for r in rows),
                {k: med(rows, k) for k in PAIRED},
            )
        h = [arm[1][k] for k in keys]
        by = collections.defaultdict(lambda: [0, 0])
        for r in h:
            by[int(m(r, "consults"))][0] += int(m(r, "resolved"))
            by[int(m(r, "consults"))][1] += 1
        print(
            name,
            "H resolved by consults",
            dict(sorted(by.items())),
            "first consult turn",
            med(h, "first_consult_turn"),
        )


if __name__ == "__main__":
    main()
