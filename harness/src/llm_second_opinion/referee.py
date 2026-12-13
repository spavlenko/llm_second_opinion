"""Phase 1A & Phase 5: Local Differential-Test Referee (`DiffReferee(arm_a, arm_b)`).

Given two candidate arms on the same experiment (e.g. `A0` vs `H-case-back`), selects between
their stored patches for each `(task, seed)` pair without seeing hidden tests:
1. Fast deterministic filter (`local_check`): apply each patch in a fresh container and run the
   repository's visible tests (cached in `local-check.json` / `local-base/<task>.json`). If
   only one patch is usable, builds, or breaks strictly fewer base tests, pick it immediately.
2. Differential-test referee: if both patches survive, differ (whitespace-ignored), and tie on
   build + broken visible tests, shuffle labels A/B deterministically and run one short offline
   local `pi` container (`max_turns=12`) with `/tmp/patch_a.diff` and `/tmp/patch_b.diff`.
   Optionally queries a cloud tie-breaker (`--tiebreak-cloud`) for one discriminating test idea.
"""

from __future__ import annotations

import json
import random
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import docker.errors

from llm_second_opinion.adapters.pi import RUN_DIR, PiAdapter, parse_jsonl
from llm_second_opinion.config import AgentSpec, Experiment, Limits
from llm_second_opinion.contracts import ModelEndpoint, RunConfig, RunIdentity
from llm_second_opinion.metering import UPSTREAM_TIMEOUT_S, USER_AGENT, MeteringProxy, preflight
from llm_second_opinion.picker import (
    BASE_DIR,
    LOCAL_CHECK,
    REFEREE_DIR,
    Visible,
    build_referee_prompt,
    local_check,
    parse_referee_pick,
    pick_local,
)
from llm_second_opinion.runtime import Runtime
from llm_second_opinion.tasks import Task

REFEREE_MAX_TURNS = 24
REFEREE_WALL_MINUTES = 12


@dataclass(frozen=True)
class PairItem:
    task: str
    seed: int
    arm_a: str
    arm_b: str
    dir_a: Path
    dir_b: Path
    patch_a: str
    patch_b: str
    resolved_a: bool
    resolved_b: bool
    reasoning_a: int
    reasoning_b: int
    image_id: str


def _done_rows(exp_dir: Path, arm: str) -> dict[tuple[str, int], sqlite3.Row]:
    con = sqlite3.connect(exp_dir / "ledger.sqlite")
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT arm, task, seed, attempt_dir, resolved, executor_reasoning_tokens, image_id "
        "FROM items WHERE status='done' AND arm = ?",
        (arm,),
    ).fetchall()
    con.close()
    return {(r["task"], r["seed"]): r for r in rows}


def load_pairs(
    exp_dir: Path, arm_a: str, arm_b: str, exp_dir_b: Path | None = None
) -> list[PairItem]:
    """Paired done items across `arm_a` (in `exp_dir`) and `arm_b` (in `exp_dir_b`, default
    `exp_dir`), matched on task and seed, from each experiment's `ledger.sqlite`."""
    dir_b = exp_dir_b or exp_dir
    rows_a, rows_b = _done_rows(exp_dir, arm_a), _done_rows(dir_b, arm_b)
    out: list[PairItem] = []
    for task, seed in sorted(rows_a.keys() & rows_b.keys()):
        ra, rb = rows_a[(task, seed)], rows_b[(task, seed)]
        da, db = exp_dir / ra["attempt_dir"], dir_b / rb["attempt_dir"]
        pa = (da / "patch.diff").read_text() if (da / "patch.diff").exists() else ""
        pb = (db / "patch.diff").read_text() if (db / "patch.diff").exists() else ""
        out.append(
            PairItem(
                task=task,
                seed=seed,
                arm_a=arm_a,
                arm_b=arm_b,
                dir_a=da,
                dir_b=db,
                patch_a=pa,
                patch_b=pb,
                resolved_a=bool(ra["resolved"]),
                resolved_b=bool(rb["resolved"]),
                reasoning_a=int(ra["executor_reasoning_tokens"] or 0),
                reasoning_b=int(rb["executor_reasoning_tokens"] or 0),
                image_id=ra["image_id"],
            )
        )
    return out


def summarize_referee_evidence(pi_jsonl: str, max_chars: int = 12000) -> str:
    """Compact digest of tool commands, outputs, and notes from `pi.jsonl` for a forced final
    verdict call when the tool loop runs out of turns without emitting `PICK: A|B`."""
    chunks: list[str] = []
    for ev in parse_jsonl(pi_jsonl):
        if not isinstance(ev, dict):
            continue
        kind = ev.get("type")
        if kind == "tool_execution_start":
            args = ev.get("args") if isinstance(ev.get("args"), dict) else {}
            cmd = args.get("command") or args.get("path") or ""
            chunks.append(f"$ {ev.get('toolName')}: {str(cmd)[:300]}")
        elif kind == "tool_execution_end":
            content = (ev.get("result") or {}).get("content")
            if isinstance(content, list):
                txt = "\n".join(b.get("text", "") for b in content if isinstance(b, dict)).strip()
            else:
                txt = str(content or "").strip()
            if txt:
                chunks.append(txt[:1200])
        elif kind == "message_end":
            msg = ev.get("message") if isinstance(ev.get("message"), dict) else {}
            if msg.get("role") == "assistant":
                content = msg.get("content") or []
                if isinstance(content, list):
                    txt = "\n".join(
                        b.get("text", "")
                        for b in content
                        if isinstance(b, dict) and b.get("type") == "text"
                    ).strip()
                    if txt:
                        chunks.append(f"[note] {txt[:800]}")
    joined = "\n".join(chunks)
    return joined[-max_chars:] if len(joined) > max_chars else joined


def force_final_verdict(
    proxy_base_url: str,
    endpoint: ModelEndpoint,
    prompt: str,
    evidence: str,
    max_tokens: int = 8192,
) -> str:
    """One tool-free streamed chat completion forcing a final `PICK: A` or `PICK: B` verdict."""
    user_msg = (
        f"{prompt}\n\n"
        "=== Evidence gathered before tool-turn budget expired ===\n"
        f"{evidence or '(no tool output captured)'}\n\n"
        "Tool budget is now exhausted. Based on the issue, diffs, and evidence above, briefly state "
        "the deciding difference (at most 120 words) and end with a single line `PICK: A` or `PICK: B`."
    )
    body: dict[str, Any] = {
        "model": endpoint.model,
        "messages": [{"role": "user", "content": user_msg}],
        "max_tokens": max_tokens,
        "stream": True,
    }
    if endpoint.temperature is not None:
        body["temperature"] = endpoint.temperature
    if endpoint.top_p is not None:
        body["top_p"] = endpoint.top_p
    if endpoint.reasoning_effort:
        # Keep forced verdict reasoning concise so `max_tokens` cannot be spent purely on thinking.
        body["reasoning_effort"] = (
            "low"
            if endpoint.reasoning_effort in ("medium", "high", "xhigh")
            else endpoint.reasoning_effort
        )
    req = urllib.request.Request(
        f"{proxy_base_url.rstrip('/')}/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    pieces: list[str] = []
    try:
        with opener.open(req, timeout=UPSTREAM_TIMEOUT_S) as resp:
            for raw in resp:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if not payload or payload == "[DONE]":
                    continue
                try:
                    chunk = json.loads(payload)
                except ValueError:
                    continue
                for choice in chunk.get("choices") or []:
                    delta = choice.get("delta") or choice.get("message") or {}
                    if isinstance(delta.get("content"), str):
                        pieces.append(delta["content"])
    except (urllib.error.URLError, OSError):
        return ""
    return "".join(pieces).strip()


def last_assistant_text(pi_jsonl: str) -> str:
    """Extract the final assistant text message from a pi.jsonl transcript."""
    last = ""
    for ev in parse_jsonl(pi_jsonl):
        msg = ev.get("message") if isinstance(ev, dict) else None
        if not isinstance(msg, dict) or msg.get("role") != "assistant":
            continue
        content = msg.get("content")
        if isinstance(content, list):
            parts = [
                c.get("text", "")
                for c in content
                if isinstance(c, dict) and c.get("type") == "text"
            ]
            text = "\n".join(p for p in parts if p).strip()
            if text:
                last = text
        elif isinstance(content, str) and content.strip():
            last = content.strip()
    return last


class DiffRefereeRunner:
    """Runs resumable two-stage DiffReferee over paired candidate patches."""

    def __init__(
        self,
        exp: Experiment,
        exp_dir: Path,
        tasks: dict[str, Task],
        executor: ModelEndpoint,
        env: dict[str, str],
        *,
        arm_a: str,
        arm_b: str,
        parallel: int = 2,
        proxy_host: str = "127.0.0.1",
    ):
        self.exp = exp
        self.exp_dir = exp_dir
        self.tasks = tasks
        self.executor = executor
        self.env = env
        self.arm_a = arm_a
        self.arm_b = arm_b
        self.parallel = parallel
        self.proxy_host = proxy_host
        self.out_dir = exp_dir / REFEREE_DIR / f"{arm_a}-vs-{arm_b}"
        self.runtime = Runtime()
        self.adapter = PiAdapter(
            exp.agents.get("pi")
            or AgentSpec(
                adapter="pi",
                version="0.99.1",
                options={
                    "context_window": 140000,
                    "max_output_tokens": 32000,
                    "compat": {"supportsReasoningEffort": True, "supportsDeveloperRole": False},
                },
            )
        )
        self.proxy: MeteringProxy | None = None
        self._base_locks: dict[str, threading.Lock] = {}
        self._lock = threading.Lock()

    def _base_lock(self, task_id: str) -> threading.Lock:
        with self._lock:
            return self._base_locks.setdefault(task_id, threading.Lock())

    def _ensure_base_check(self, task: Task, image_id: str) -> dict[str, Any]:
        path = self.exp_dir / BASE_DIR / f"{task.id}.json"
        with self._base_lock(task.id):
            if path.exists():
                return json.loads(path.read_text())
            box = self.runtime.start(
                image_id,
                self.exp.execution.cpus,
                self.exp.execution.memory_gb,
                f"referee-base {task.id}",
            )
            try:
                rec = local_check(box, task, "", self.exp.execution.grade_minutes * 60)
            finally:
                box.remove()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(rec, indent=2))
            return rec

    def _ensure_local_check(
        self, task: Task, image_id: str, attempt_dir: Path, patch: str
    ) -> dict[str, Any]:
        path = attempt_dir / LOCAL_CHECK
        if path.exists():
            return json.loads(path.read_text())
        if not patch.strip():
            rec = {
                "applied": False,
                "build_failed": True,
                "timed_out": False,
                "passed": [],
                "failed": [],
                "duration_s": 0.0,
            }
            path.write_text(json.dumps(rec, indent=2))
            return rec
        box = self.runtime.start(
            image_id,
            self.exp.execution.cpus,
            self.exp.execution.memory_gb,
            f"referee-check {task.id}",
        )
        try:
            rec = local_check(box, task, patch, self.exp.execution.grade_minutes * 60)
        finally:
            box.remove()
        path.write_text(json.dumps(rec, indent=2))
        return rec

    def _has_image(self, image_id: str) -> bool:
        try:
            self.runtime.client.images.get(image_id)
            return True
        except docker.errors.ImageNotFound:
            return False

    def _run_pair(self, pair: PairItem) -> dict[str, Any]:
        rec_path = self.out_dir / f"{pair.task}-s{pair.seed}.json"
        if rec_path.exists():
            return json.loads(rec_path.read_text())
        if not self._has_image(pair.image_id):
            rec = {
                "task": pair.task,
                "seed": pair.seed,
                "arm_a": pair.arm_a,
                "arm_b": pair.arm_b,
                "local_pick": pair.arm_a,
                "pick": pair.arm_a,
                "refereed": False,
                "fallback": True,
                "skipped_missing_image": True,
                "resolved_a": pair.resolved_a,
                "resolved_b": pair.resolved_b,
                "local_resolved": pair.resolved_a,
                "referee_resolved": pair.resolved_a,
                "oracle_resolved": pair.resolved_a or pair.resolved_b,
            }
            self.out_dir.mkdir(parents=True, exist_ok=True)
            rec_path.write_text(json.dumps(rec, indent=2))
            return rec
        task = self.tasks[pair.task]
        base = self._ensure_base_check(task, pair.image_id)
        chk_a = self._ensure_local_check(task, pair.image_id, pair.dir_a, pair.patch_a)
        chk_b = self._ensure_local_check(task, pair.image_id, pair.dir_b, pair.patch_b)
        vis_a = Visible(0, not pair.patch_a.strip(), chk_a, pair.reasoning_a)
        vis_b = Visible(1, not pair.patch_b.strip(), chk_b, pair.reasoning_b)
        local_winner = self.arm_a if pick_local([vis_a, vis_b], base).seed == 0 else self.arm_b

        # Stage 1 fast filter: run LLM referee only if both patches are usable, build, tie on
        # broken visible tests, and differ semantically (non-whitespace).
        both_build = (
            vis_a.usable()
            and vis_b.usable()
            and not chk_a["build_failed"]
            and not chk_b["build_failed"]
        )
        tied = both_build and vis_a.broken(base) == vis_b.broken(base)
        distinct = re.sub(r"\s+", "", pair.patch_a) != re.sub(r"\s+", "", pair.patch_b)

        rec: dict[str, Any] = {
            "task": pair.task,
            "seed": pair.seed,
            "arm_a": pair.arm_a,
            "arm_b": pair.arm_b,
            "local_pick": local_winner,
            "pick": local_winner,
            "refereed": False,
            "fallback": False,
            "resolved_a": pair.resolved_a,
            "resolved_b": pair.resolved_b,
        }
        if tied and distinct:
            # Deterministic A/B shuffle to prevent position bias.
            order = [(pair.arm_a, pair.patch_a), (pair.arm_b, pair.patch_b)]
            random.Random(f"referee/{pair.task}/{pair.seed}").shuffle(order)
            labels = {"A": order[0][0], "B": order[1][0]}
            prompt = build_referee_prompt(task.problem_statement, order[0][1], order[1][1])
            ref_dir = self.out_dir / f"{pair.task}-s{pair.seed}"
            ref_dir.mkdir(parents=True, exist_ok=True)
            assert self.proxy is not None
            meter = self.proxy.register({"executor": self.executor}, ref_dir / "usage.jsonl", None)
            layer = self.adapter.build_layer(pair.image_id)
            box = self.runtime.start(
                layer.image,
                self.exp.execution.cpus,
                self.exp.execution.memory_gb,
                f"referee {pair.task} s{pair.seed}",
                volumes=layer.volumes,
                offline=True,
            )
            box.allow_host_port(self.proxy.port)
            try:
                box.write("/tmp/patch_a.diff", order[0][1])
                box.write("/tmp/patch_b.diff", order[1][1])
                cfg = RunConfig(
                    run=RunIdentity(
                        experiment=self.exp.name,
                        arm=f"referee-{pair.arm_a}-{pair.arm_b}",
                        task=pair.task,
                        seed=pair.seed,
                        config_hash="referee-v1",
                    ),
                    executor=self.executor.model_copy(
                        update={
                            "base_url": self.proxy.url(meter, "executor"),
                            "api_key_env": None,
                            "headers": {},
                            "header_env": {},
                        }
                    ),
                )
                limits = Limits(
                    wall_minutes=REFEREE_WALL_MINUTES, max_turns=REFEREE_MAX_TURNS, internet=False
                )
                t0 = time.monotonic()
                res = self.adapter.run(box, task, cfg, limits, {}, prompt_override=prompt)
                pi_log = box.read(f"{RUN_DIR}/pi.jsonl") or ""
                (ref_dir / "pi.jsonl").write_text(pi_log)
                final_text = last_assistant_text(pi_log)
                picked_label = parse_referee_pick(final_text)
                forced_verdict = False
                if picked_label not in labels:
                    host_url = self.proxy.url(meter, "executor", self.proxy.server_address[0])
                    forced_text = force_final_verdict(
                        host_url,
                        self.executor,
                        prompt,
                        summarize_referee_evidence(pi_log),
                    )
                    if forced_text:
                        (ref_dir / "forced-verdict.txt").write_text(forced_text)
                        forced_pick = parse_referee_pick(forced_text)
                        if forced_pick in labels:
                            picked_label = forced_pick
                            final_text = forced_text
                            forced_verdict = True
                rec |= {
                    "refereed": True,
                    "labels": labels,
                    "picked_label": picked_label,
                    "pick": labels.get(picked_label, local_winner)
                    if picked_label
                    else local_winner,
                    "fallback": picked_label not in labels,
                    "forced_verdict": forced_verdict,
                    "turns": res.turns,
                    "duration_s": round(time.monotonic() - t0, 1),
                    "final_excerpt": final_text[-600:],
                }
            finally:
                box.remove()
                meter.close(UPSTREAM_TIMEOUT_S)
                self.proxy.unregister(meter)

        rec["local_resolved"] = (
            pair.resolved_a if rec["local_pick"] == pair.arm_a else pair.resolved_b
        )
        rec["referee_resolved"] = pair.resolved_a if rec["pick"] == pair.arm_a else pair.resolved_b
        rec["oracle_resolved"] = pair.resolved_a or pair.resolved_b
        self.out_dir.mkdir(parents=True, exist_ok=True)
        rec_path.write_text(json.dumps(rec, indent=2))
        return rec

    def run_all(
        self, pairs: list[PairItem], *, check_preflight: bool = True, echo=print
    ) -> list[dict[str, Any]]:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.proxy = MeteringProxy(self.proxy_host, env=self.env).start()
        try:
            if check_preflight:
                pf = (
                    self.exp_dir
                    / "preflight"
                    / f"{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}-referee"
                )
                preflight(self.proxy, {"executor": self.executor}, pf)
            # Pre-build pi bundle volume once before worker threads start.
            self.adapter.bundle_image()
            results: list[dict[str, Any]] = []
            with ThreadPoolExecutor(max_workers=self.parallel) as pool:
                for rec in pool.map(self._run_pair, pairs):
                    results.append(rec)
                    tag = "refereed" if rec["refereed"] else "local"
                    echo(
                        f"  {rec['task']} s{rec['seed']}: {tag} -> {rec['pick']} "
                        f"(res={int(rec['referee_resolved'])}, A={int(rec['resolved_a'])}, B={int(rec['resolved_b'])})"
                    )
            return results
        finally:
            self.proxy.stop()
            self.proxy = None
            self.runtime.close()
