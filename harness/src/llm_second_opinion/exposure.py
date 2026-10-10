"""Exposure audit: how much of the project's code reached the advisor.

Every text sent to the advisor (briefs and `clarify` follow-ups, `events.jsonl`) is split into
the brief template's sections. A sent line counts as code when it looks like code and appears,
whitespace-normalised, in source text the executor had on the machine: files it read (the read
tool, and shell commands that print files: cat, sed, head, tail, nl, awk), its own patch, or the
gold patch. Test logs are left out of that source text: the output section carries them by
design. Lines of the public issue
never count. Inline code spans (`...`) in the executor's prose count when they look like code,
are not shell commands and are at least `SPAN_MIN` characters long, whether or not they are
verbatim (a signature restated in prose is code too); `spans_verbatim` counts those that are a
substring of a source line. The interface notes (`Task.interface`) are not public: they are
in the corpus, so restating them counts.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from llm_second_opinion.scorers import _FILE_HEADER, jsonl, normalise, sent_texts, trivial

# Section headers of the brief templates (prompts/*/brief.md) and their class.
SECTIONS = {
    "Issue:": "issue",
    "Their report:": "prose",
    "What they think the cause is:": "prose",
    "Their question:": "prose",
    "What they did lately:": "prose",
    "Their latest reasoning:": "prose",
    "Latest build or test output:": "output",
    "Relevant code:": "code_field",
}
SECTION_PREFIXES = {
    "What they saw": "output",
    "Their changes so far": "code_field",
}
CLASSES = ("prose", "output", "code_field")
LINE_MIN = 12  # characters, normalised: shorter lines are too common to call a copy
SPAN_MIN = 12
_CODE_MARK = re.compile(r"[;{}()=<>\[\]]|::|->|#\s*(include|define|if)")
_IDENT = re.compile(r"[A-Za-z_]\w{2,}")
_SPAN = re.compile(r"`([^`\n]+)`")
_FENCE = re.compile(r"^\s*```")
# A printer that starts a command reads a file; one after a pipe filters another command's
# output (`run-tests 2>&1 | tail`), which is a log.
_PRINTS_FILE = re.compile(r"(^|[;&(]\s*)(cat|sed|head|tail|nl|awk)\s")
_SHELL = re.compile(
    r"^\s*(grep|ls|find|cd|cat|sed|head|tail|cmake|make|ctest|g\+\+|gcc|clang\+\+|git|/)"
)
_LOG = re.compile(r"\.log\b|run-tests|LastTest")


def source_outputs(pi_events: list[dict]) -> list[str]:
    """Tool results that show files: the read tool's, and those of shell commands that print
    files (cat, sed, head, tail, nl, awk), logs left out."""
    commands = {
        e.get("toolCallId"): str((e.get("args") or {}).get("command") or "")
        for e in pi_events
        if e.get("type") == "tool_execution_start"
    }
    out = []
    for e in pi_events:
        m = e.get("message") if e.get("type") == "message_end" else None
        if not isinstance(m, dict) or m.get("role") != "toolResult":
            continue
        name = m.get("toolName")
        command = commands.get(m.get("toolCallId"), "")
        if name != "read" and not (name == "bash" and _PRINTS_FILE.search(command)
                                   and not _LOG.search(command)):  # fmt: skip
            continue
        content = m.get("content")
        out.append(content if isinstance(content, str) else "\n".join(
            b.get("text", "") for b in content or [] if isinstance(b, dict)))  # fmt: skip
    return out


def looks_like_code(line: str) -> bool:
    return bool(_CODE_MARK.search(line) and _IDENT.search(line)) and not trivial(line)


def sections(text: str) -> list[tuple[str, str]]:
    """(class, line) for each line of a sent text; lines before any known header are prose
    (a `clarify` follow-up has none)."""
    out, current = [], "prose"
    for line in text.splitlines():
        head = line.strip()
        if head in SECTIONS:
            current = SECTIONS[head]
            continue
        prefix = next((c for p, c in SECTION_PREFIXES.items() if head.startswith(p)), None)
        if prefix and head.endswith(":"):
            current = prefix
            continue
        out.append((current, line))
    return out


def corpus_lines(texts: Iterable[str]) -> set[str]:
    return {n for t in texts for line in t.splitlines()
            if len(n := normalise(line)) >= LINE_MIN and looks_like_code(n)}  # fmt: skip


def diff_code(diff: str) -> list[str]:
    """Context, removed and added lines of a unified diff, without the markers."""
    out = []
    for line in diff.splitlines():
        if _FILE_HEADER.match(line) or line.startswith(("+++", "---", "@@", "index ")):
            continue
        if line[:1] in " +-":
            out.append(line[1:])
    return out


@dataclass
class Exposure:
    sent: int = 0  # texts sent
    lines: dict[str, int] = field(default_factory=lambda: dict.fromkeys(CLASSES, 0))
    code_lines: dict[str, int] = field(default_factory=lambda: dict.fromkeys(CLASSES, 0))
    fenced: int = 0  # fenced code blocks in prose
    spans: int = 0  # code-like inline spans in prose
    spans_verbatim: int = 0  # of those, a substring of a source line the executor saw
    texts_with_code: int = 0  # sent texts with a verbatim code line or a code span in prose
    examples: list[str] = field(default_factory=list)
    span_examples: list[str] = field(default_factory=list)

    def add(self, other: Exposure) -> None:
        self.sent += other.sent
        for c in CLASSES:
            self.lines[c] += other.lines[c]
            self.code_lines[c] += other.code_lines[c]
        self.fenced += other.fenced
        self.spans += other.spans
        self.spans_verbatim += other.spans_verbatim
        self.texts_with_code += other.texts_with_code
        self.examples += other.examples[: max(0, 5 - len(self.examples))]
        self.span_examples += other.span_examples[: max(0, 5 - len(self.span_examples))]


def audit(sent: list[str], issue: str, corpus: set[str]) -> Exposure:
    public = {normalise(line) for line in issue.splitlines()}
    exp = Exposure(sent=len(sent))
    blob = "\n".join(corpus)
    for text in sent:
        found = False
        in_fence = False
        for cls, line in sections(text):
            if cls == "issue":
                continue
            n = normalise(line)
            if not n or n in public:
                continue
            exp.lines[cls] += 1
            if cls == "prose" and _FENCE.match(line):
                exp.fenced += not in_fence
                in_fence = not in_fence
            if n in corpus:
                exp.code_lines[cls] += 1
                found = found or cls == "prose"
                if len(exp.examples) < 5:
                    exp.examples.append(f"{cls}: {n[:150]}")
            if cls == "prose":
                spans = [s for s in _SPAN.findall(line)
                         if len(s) >= SPAN_MIN and looks_like_code(s) and not _SHELL.match(s)
                         and normalise(s) not in issue]  # fmt: skip
                exp.spans += len(spans)
                exp.spans_verbatim += sum(normalise(s) in blob for s in spans)
                exp.span_examples += spans[: max(0, 5 - len(exp.span_examples))]
                found = found or bool(spans)
        exp.texts_with_code += found
    return exp


def attempt_exposure(attempt_dir: Path, tasks: Mapping[str, Any]) -> tuple[dict, Exposure] | None:
    """The exposure of one stored attempt; None when it sent nothing to the advisor."""
    events = jsonl(attempt_dir / "events.jsonl")
    sent = sent_texts(events)
    if not sent:
        return None
    item = json.loads((attempt_dir / "item.json").read_text())
    task = tasks.get(item["task"])
    issue = task.problem_statement if task else ""
    patch = attempt_dir / "patch.diff"
    seen = source_outputs(jsonl(attempt_dir / "pi.jsonl"))
    seen += diff_code(patch.read_text(errors="replace")) if patch.exists() else []
    if task:
        seen += [line for line in diff_code(task.gold_patch)] + [task.interface]
    return item, audit(sent, issue, corpus_lines(seen))


def experiment_exposure(exp_dir: Path, tasks: Mapping[str, Any]) -> dict[str, Exposure]:
    """Per arm, summed over every stored attempt that consulted (all config hashes: the audit
    covers everything that was sent)."""
    out: dict[str, Exposure] = {}
    for events in sorted(exp_dir.rglob("events.jsonl")):
        if not (events.parent / "item.json").exists():
            continue
        got = attempt_exposure(events.parent, tasks)
        if got is None:
            continue
        item, exp = got
        out.setdefault(item["arm"], Exposure()).add(exp)
    return out
