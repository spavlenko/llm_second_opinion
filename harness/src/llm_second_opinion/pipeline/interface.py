"""Interface tasks: the hidden tests use a name that only the upstream fix brings in.

A name the gold patch adds, that the test patch's added code uses, that the issue never
mentions and that the base repository does not have (`git grep` in the task image), a
header the tests include that the fix creates, or a file the test patch creates that the fix
wires in (Multi-SWE-bench splits patches by path, so a source file named like a test, e.g.
`catch_test_case_info_hasher.cpp`, lands in the test patch and the fix only adds it to the
build), or a
name the tests reach under a qualifier the base repository never uses for it while it uses
another (the fix moved it: fmt-1407 tests `fmt::has_formatter`, the base has only
`internal::has_formatter`). An agent can only match such a name by designing as the maintainers did or by recalling their fix,
so results are reported with and without these tasks (`bench report --exclude`).
"""

from __future__ import annotations

import re
import shlex
from collections.abc import Callable

from llm_second_opinion.tasks import Task

NAME = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{4,}\b")
# Overlapping, so `a::b::name` yields both `a::b` and `b::name`.
QUALIFIED = re.compile(r"(?=\b([A-Za-z_]\w*)::([A-Za-z_]\w{4,})\b)")
# Code only: changelogs and docs name other libraries' scopes (json's `Json::Value`, jsoncpp).
SOURCES = "-- '*.h' '*.hh' '*.hpp' '*.hxx' '*.ipp' '*.inl' '*.c' '*.cc' '*.cpp' '*.cxx'"
INCLUDE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]')
_STRINGS_AND_COMMENTS = re.compile(r'//.*|/\*.*?\*/|"(?:\\.|[^"\\])*"')
# Quoted string literals (double or single quotes, >= 4 chars with letters) for exact error-prose checks.
_LITERAL = re.compile(r'"((?:\\.|[^"\\]){4,})"|\'((?:\\.|[^\'\\]){4,})\'')


def _added(patch: str, sign: str) -> list[str]:
    """The added (`+`) or removed (`-`) lines of a unified diff, without the file headers."""
    lines = patch.splitlines()
    return [line[1:] for line in lines if line.startswith(sign) and not line.startswith(sign * 3)]


def _code(lines: list[str]) -> list[str]:
    return [_STRINGS_AND_COMMENTS.sub(" ", line) for line in lines
            if not line.lstrip().startswith(("*", "/*", "#include", "# include"))]  # fmt: skip


def _code_names(lines: list[str]) -> set[str]:
    return {n for line in _code(lines) for n in NAME.findall(line)}


def qualified(task: Task) -> list[str]:
    """`scope::name` forms the tests' added code uses that the issue does not mention."""
    found = {f"{q}::{n}" for line in _code(_added(task.test_patch, "+"))
             for q, n in QUALIFIED.findall(line)}  # fmt: skip
    return sorted(f for f in found if f not in task.problem_statement)


def _new_files(patch: str) -> set[str]:
    return set(re.findall(r"^\+\+\+ b/(\S+)", patch, re.MULTILINE)) - set(
        re.findall(r"^--- a/(\S+)", patch, re.MULTILINE)
    )


def candidates(task: Task) -> tuple[list[str], list[str]]:
    """Names and included headers to look up in the base repository."""
    gold = _code_names(_added(task.gold_patch, "+")) - _code_names(_added(task.gold_patch, "-"))
    names = sorted(
        n for n in gold & _code_names(_added(task.test_patch, "+"))
        if n not in task.problem_statement
    )  # fmt: skip
    created = _new_files(task.gold_patch)
    included = {m.group(1) for line in _added(task.test_patch, "+") if (m := INCLUDE.match(line))}
    headers = sorted(h for h in included if any(f == h or f.endswith("/" + h) for f in created))
    return names, headers


def lookup_checks(names: list[str], headers: list[str], scoped: list[str] = ()) -> list[str]:
    """Shell commands for the task's workdir printing each name or header it lacks, and each
    `scope::name` it never writes that way while it qualifies the name otherwise."""
    checks = [f"git grep -qw -e {shlex.quote(n)} || echo {shlex.quote(n)}" for n in names]
    for q in scoped:
        name = q.rsplit("::", 1)[1]
        scope = q.rsplit("::", 1)[0]
        # The base qualifies other names with this scope (not a test's own namespace or
        # template parameter) and this name with another scope, never with this one.
        known = "(^|[^A-Za-z0-9_])" + scope + "::"
        other = "[A-Za-z0-9_]::" + name + "([^A-Za-z0-9_]|$)"
        checks.append(
            f"git grep -qw -e {shlex.quote(q)} {SOURCES} "
            f"|| ! git grep -qE {shlex.quote(known)} {SOURCES} "
            f"|| ! git grep -qE {shlex.quote(other)} {SOURCES} || echo {shlex.quote(q)}"
        )
    checks += [
        f"git ls-files | grep -qE {shlex.quote('(^|/)' + re.escape(h) + '$')} || echo {shlex.quote(h)}"
        for h in headers
    ]
    return checks


def lookup_command(names: list[str], headers: list[str], scoped: list[str] = ()) -> str:
    return "; ".join(lookup_checks(names, headers, scoped)) or "true"


def wired(task: Task) -> list[str]:
    """Files the test patch creates that the fix's added lines name."""
    added = "\n".join(_added(task.gold_patch, "+"))
    return sorted(f for f in _new_files(task.test_patch) if f.rsplit("/", 1)[-1] in added)


def _string_literals(lines: list[str]) -> set[str]:
    out: set[str] = set()
    for line in lines:
        if line.lstrip().startswith(("//", "#", "/*", "*")):
            continue
        for m in _LITERAL.finditer(line):
            lit = (m.group(1) or m.group(2) or "").strip()
            if len(lit) >= 4 and re.search(r"[A-Za-z]{3,}", lit) and " " in lit:
                out.add(lit)
    return out


def new_string_literals(task: Task) -> list[str]:
    """Exact prose/error string literals added by `gold_patch` and asserted in `test_patch`
    that do not appear in `problem_statement` (Study 2 Gate #2)."""
    gold = _string_literals(_added(task.gold_patch, "+")) - _string_literals(
        _added(task.gold_patch, "-")
    )
    tests = _string_literals(_added(task.test_patch, "+"))
    return sorted(s for s in gold & tests if s not in task.problem_statement)


def string_lookup_checks(literals: list[str]) -> list[str]:
    """Shell commands printing each string literal absent from the base repository."""
    return [
        f"git grep -qF -e {shlex.quote(s)} || echo {shlex.quote('STR:' + s)}" for s in literals
    ]


def new_names(
    task: Task, run: Callable[[str], str], *, include_strings: bool = False
) -> list[str]:
    """The names, headers and files the hidden tests need from the fix; `run` executes a
    shell command in the task's base repository and returns its output. Empty: a logic task.
    With `include_strings=True`, also flags unstated exact error-prose literals (`STR:...`)."""
    names, headers = candidates(task)
    checks = lookup_checks(names, headers, qualified(task))
    if include_strings:
        checks += string_lookup_checks(new_string_literals(task))
    # In batches: a test patch can use hundreds of qualified names, past the exec size limit.
    found: list[str] = []
    for i in range(0, len(checks), 40):
        out = run("; ".join(checks[i : i + 40]))
        for line in out.splitlines():
            s = line.strip()
            if not s:
                continue
            if s.startswith("STR:"):
                found.append(s)
            else:
                found.extend(s.split())
    return found + wired(task)


def recalled(patch: str, names: list[str]) -> list[str]:
    """The interface names a run's patch brings in: a name in its added lines (a `scope::name`
    by its last part), or a header or file it creates or edits. For a moved scope this is weak
    both ways: the fix that only moves a declaration (fmt-1407) adds no such line, and a patch
    that merely uses the old name counts."""
    added = "\n".join(_added(patch, "+"))
    files = set(re.findall(r"^\+\+\+ b/(\S+)", patch, re.MULTILINE))
    out = []
    for n in names:
        bare = n.rsplit("::", 1)[-1]
        in_files = any(f == n or f.endswith("/" + n) for f in files)
        if in_files or re.search(rf"(?<![A-Za-z0-9_]){re.escape(bare)}(?![A-Za-z0-9_])", added):
            out.append(n)
    return out
