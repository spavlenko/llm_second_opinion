import json

from llm_second_opinion.picker import (
    BASE_DIR,
    LOCAL_CHECK,
    Group,
    Visible,
    build_referee_prompt,
    build_tiebreaker_prompt,
    compose,
    diff_referee_candidates,
    parse_referee_pick,
    pick_least_reasoning,
    pick_local,
)

BASE = {"passed": ["a", "b", "c"], "failed": []}


def check(passed=("a", "b", "c"), build_failed=False, applied=True, timed_out=False):
    return {
        "applied": applied,
        "build_failed": build_failed,
        "timed_out": timed_out,
        "passed": list(passed),
        "failed": [],
    }


def test_local_prefers_a_build_then_fewest_broken_then_least_reasoning():
    broke_build = Visible(0, False, check(passed=(), build_failed=True), 10)
    breaks_one = Visible(1, False, check(passed=("a", "b")), 20)
    clean_slow = Visible(2, False, check(), 900)
    clean_fast = Visible(3, False, check(), 500)
    cands = [broke_build, breaks_one, clean_slow, clean_fast]
    assert pick_local(cands, BASE) is clean_fast
    assert pick_local([broke_build, breaks_one], BASE) is breaks_one
    assert pick_least_reasoning(cands, BASE) is broke_build


def test_empty_or_unappliable_patches_are_picked_only_when_nothing_else_is_left():
    empty = Visible(0, True, check(), 1)
    unapplied = Visible(1, False, check(applied=False, passed=()), 2)
    real = Visible(2, False, check(passed=(), build_failed=True), 3)
    assert pick_local([empty, unapplied, real], BASE) is real
    assert pick_least_reasoning([empty, unapplied, real], BASE) is real
    assert pick_local([empty, unapplied], BASE) is empty


def test_compose_scores_each_rule_by_grade_without_showing_it_to_the_rules(tmp_path):
    (tmp_path / BASE_DIR).mkdir()
    (tmp_path / BASE_DIR / "t.json").write_text(json.dumps(BASE))
    rows = []
    # seeds 0-2: only seed 1 resolves, and it also has the clean local check
    # seeds 3-5: none resolves; seed 6 alone is an incomplete group and is left out
    for seed in range(7):
        d = tmp_path / f"s{seed}"
        d.mkdir()
        (d / "patch.diff").write_text("diff --git a/x b/x\n+y\n")
        clean = seed in (1, 4)
        (d / LOCAL_CHECK).write_text(json.dumps(check(build_failed=not clean)))
        rows.append(
            {
                "task": "t",
                "seed": seed,
                "attempt_dir": f"s{seed}",
                "resolved": int(seed == 1),
                "executor_reasoning_tokens": 100 - seed,
            }
        )
    got = compose(tmp_path, rows, 3)
    assert [(r["seed"], r["candidates"]) for r in got] == [(0, "0/1/2"), (1, "3/4/5")]
    first, second = got
    assert first["oracle"] == 1 and abs(first["mean"] - 1 / 3) < 1e-9
    assert first["local"] == 1 and first["local seed"] == 1
    assert first["least reasoning"] == 0 and first["least reasoning seed"] == 2
    assert second["oracle"] == 0 and second["local"] == 0


def test_compose_leaves_out_groups_with_a_missing_check(tmp_path):
    (tmp_path / BASE_DIR).mkdir()
    (tmp_path / BASE_DIR / "t.json").write_text(json.dumps(BASE))
    rows = []
    for seed in range(3):
        (tmp_path / f"s{seed}").mkdir()
        if seed:
            (tmp_path / f"s{seed}" / LOCAL_CHECK).write_text(json.dumps(check()))
        rows.append(
            {"task": "t", "seed": seed, "attempt_dir": f"s{seed}", "resolved": 0,
             "executor_reasoning_tokens": 1}
        )  # fmt: skip
    assert compose(tmp_path, rows, 3) == []


def test_diff_referee_filters_dedups_and_parses_picks():
    v0 = Visible(0, False, check(passed=("a", "b", "c")), 200)
    v1 = Visible(1, False, check(passed=("a", "b", "c")), 150)
    v2 = Visible(2, False, check(passed=("a", "b")), 50)  # breaks test c
    g = Group(
        task="t1",
        s=0,
        visible=[v0, v1, v2],
        patches={0: "diff a\n+foo\n", 1: "diff a\n+bar\n", 2: "diff a\n+baz\n"},
        resolved={0: False, 1: True, 2: False},
        base=BASE,
    )
    cands = diff_referee_candidates(g)
    assert {c.seed for c in cands} == {0, 1}
    # Identical patches collapse to 1 candidate (no referee needed)
    g_same = Group(
        "t1", 0, [v0, v1], {0: "diff a\n+foo\n", 1: "diff a\n +foo \n"}, {0: True, 1: True}, BASE
    )
    assert len(diff_referee_candidates(g_same)) == 1

    prompt = build_referee_prompt(
        "Crash on empty", "+foo", "+bar", cloud_probe="Try empty input ''"
    )
    assert "<patch_a>" in prompt and "Try empty input ''" in prompt
    tb = build_tiebreaker_prompt("Crash on empty", "Guard empty", "Return default")
    assert "Approach A:" in tb and "Approach B:" in tb
    assert parse_referee_pick("Testing...\n**PICK: B**") == "B"
    assert parse_referee_pick("PICK: A\nlater\nPICK: b") == "B"
    assert parse_referee_pick("No decision") is None


def test_referee_evidence_digest_and_forced_final_verdict():
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    from llm_second_opinion.contracts import ModelEndpoint
    from llm_second_opinion.referee import force_final_verdict, summarize_referee_evidence

    pi_log = "\n".join(
        [
            json.dumps(
                {
                    "type": "tool_execution_start",
                    "toolName": "bash",
                    "args": {"command": "pytest -k edge"},
                }
            ),
            json.dumps(
                {
                    "type": "tool_execution_end",
                    "result": {
                        "content": [{"type": "text", "text": "Patch A crashed; Patch B passed"}]
                    },
                }
            ),
            json.dumps(
                {
                    "type": "message_end",
                    "message": {
                        "role": "assistant",
                        "content": [{"type": "text", "text": "Patch B handles empty string."}],
                    },
                }
            ),
        ]
    )
    digest = summarize_referee_evidence(pi_log)
    assert "pytest -k edge" in digest
    assert "Patch A crashed; Patch B passed" in digest
    assert "Patch B handles empty string." in digest

    captured: list[dict] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            captured.append(json.loads(self.rfile.read(length)))
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            chunks = [
                {"choices": [{"delta": {"content": "Patch B avoids the null deref.\n"}}]},
                {
                    "choices": [{"delta": {"content": "PICK: B\n"}}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 8},
                },
            ]
            for c in chunks:
                self.wfile.write(f"data: {json.dumps(c)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")

        def log_message(self, *_args):
            pass

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    th = threading.Thread(target=srv.handle_request, daemon=True)
    th.start()
    try:
        ep = ModelEndpoint(
            base_url=f"http://127.0.0.1:{srv.server_port}/v1",
            model="qwen3.8-27b",
            reasoning_effort="medium",
        )
        verdict = force_final_verdict(ep.base_url, ep, "Compare A and B", digest)
    finally:
        srv.server_close()

    assert parse_referee_pick(verdict) == "B"
    assert captured and captured[0]["reasoning_effort"] == "low"
