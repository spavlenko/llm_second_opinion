"""Interface tasks: the hidden tests use a name that only the upstream fix brings in.

A name the gold patch adds, that the test patch's added code uses, that the issue never
mentions and that the base repository does not have (`git grep` in the task image), a
header the tests include that the fix creates, or a file the test patch creates that the fix
wires in (Multi-SWE-bench splits patches by path, so a source file named like a test, e.g.
`catch_test_case_info_hasher.cpp`, lands in the test patch and the fix only adds it to the
build). An agent
can only match such a name by designing as the maintainers did or by recalling their fix,
so results are reported with and without these tasks (`bench report --exclude`).
"""

from __future__ import annotations

import re
import shlex
from collections.abc import Callable

from llm_second_opinion.tasks import Task

NAME = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{4,}\b")
INCLUDE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]')
_STRINGS_AND_COMMENTS = re.compile(r'//.*|/\*.*?\*/|"(?:\\.|[^"\\])*"')


def _added(patch: str, sign: str) -> list[str]:
    """The added (`+`) or removed (`-`) lines of a unified diff, without the file headers."""
    lines = patch.splitlines()
    return [line[1:] for line in lines if line.startswith(sign) and not line.startswith(sign * 3)]


def _code_names(lines: list[str]) -> set[str]:
    out: set[str] = set()
    for line in lines:
        if line.lstrip().startswith(("*", "/*", "#include", "# include")):
            continue
        out |= set(NAME.findall(_STRINGS_AND_COMMENTS.sub(" ", line)))
    return out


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


def lookup_command(names: list[str], headers: list[str]) -> str:
    """A shell command for the task's workdir printing each name or header it lacks."""
    checks = [f"git grep -qw -e {shlex.quote(n)} || echo {shlex.quote(n)}" for n in names]
    checks += [
        f"git ls-files | grep -qE {shlex.quote('(^|/)' + re.escape(h) + '$')} || echo {shlex.quote(h)}"
        for h in headers
    ]
    return "; ".join(checks) or "true"


def wired(task: Task) -> list[str]:
    """Files the test patch creates that the fix's added lines name."""
    added = "\n".join(_added(task.gold_patch, "+"))
    return sorted(f for f in _new_files(task.test_patch) if f.rsplit("/", 1)[-1] in added)


def new_names(task: Task, run: Callable[[str], str]) -> list[str]:
    """The names, headers and files the hidden tests need from the fix; `run` executes a
    shell command in the task's base repository and returns its output. Empty: a logic task."""
    names, headers = candidates(task)
    found = run(lookup_command(names, headers)).split() if names or headers else []
    return found + wired(task)
