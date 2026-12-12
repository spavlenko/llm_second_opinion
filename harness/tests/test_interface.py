import re

from click.testing import CliRunner

from llm_second_opinion.adapters.pi import PROMPT, task_prompt
from llm_second_opinion.cli import main
from llm_second_opinion.pipeline.interface import (
    candidates,
    lookup_command,
    new_names,
    new_string_literals,
    qualified,
    recalled,
)
from llm_second_opinion.tasks import Manifest, Task

GOLD = """\
diff --git a/src/lib.hpp b/src/lib.hpp
--- a/src/lib.hpp
+++ b/src/lib.hpp
@@ -1,2 +1,3 @@
-int old_name();
+int fresh_name();  // helper_in_comment
+const char* s = "string_name";
diff --git a/src/hasher.hpp b/src/hasher.hpp
new file mode 100644
--- /dev/null
+++ b/src/hasher.hpp
@@ -0,0 +1 @@
+struct Hasher {};
diff --git a/CMakeLists.txt b/CMakeLists.txt
--- a/CMakeLists.txt
+++ b/CMakeLists.txt
@@ -1 +1,2 @@
+  src/registry_test_helper.cpp
"""
TESTS = """\
diff --git a/src/registry_test_helper.cpp b/src/registry_test_helper.cpp
new file mode 100644
--- /dev/null
+++ b/src/registry_test_helper.cpp
@@ -0,0 +1 @@
+int x;
diff --git a/tests/t.cpp b/tests/t.cpp
--- a/tests/t.cpp
+++ b/tests/t.cpp
@@ -1 +1,5 @@
+#include <vector>
+#include "hasher.hpp"
+int a = fresh_name() + old_name() + issue_name();
+// helper_in_comment string_name
"""


def task(**kw):
    return Task(id="t", image="i", eval_command="run", gold_patch=GOLD, test_patch=TESTS,
                problem_statement="Please add issue_name.", **kw)  # fmt: skip


def test_candidates_are_names_the_fix_adds_and_the_tests_use():
    names, headers = candidates(task())
    # old_name was in the fix's removed lines, issue_name is in the issue; comments and strings
    # do not count; <vector> is not a header the fix creates.
    assert names == ["fresh_name"]
    assert headers == ["hasher.hpp"]


def test_new_names_keeps_what_the_base_repository_lacks():
    commands = []

    def run(cmd):
        commands.append(cmd)
        return "fresh_name\n"

    assert new_names(task(), run) == ["fresh_name", "src/registry_test_helper.cpp"]
    assert commands == [lookup_command(["fresh_name"], ["hasher.hpp"])]
    assert "git grep -qw -e fresh_name || echo fresh_name" in commands[0]


def test_a_logic_task_needs_no_lookup():
    t = task().model_copy(
        update={"gold_patch": "", "test_patch": TESTS.split("diff --git a/tests")[0]}
    )
    assert new_names(t, lambda cmd: (_ for _ in ()).throw(AssertionError(cmd))) == []


def test_a_name_the_fix_moves_to_another_scope():
    """fmt-1407: the fix moves `has_formatter` out of `internal`; the tests use
    `fmt::has_formatter`, a form the base repository never writes."""
    tests = '+  static_assert(fmt::has_formatter<int, ctx>::value, "");  // other::ignored\n'
    t = task().model_copy(update={"gold_patch": "", "test_patch": tests})
    assert qualified(t) == ["fmt::has_formatter"]
    commands = []

    def run(cmd):
        commands.append(cmd)
        return "fmt::has_formatter\n"

    assert new_names(t, run) == ["fmt::has_formatter"]
    assert "'[A-Za-z0-9_]::has_formatter([^A-Za-z0-9_]|$)'" in commands[0]


def test_recalled_names_in_a_runs_patch():
    patch = (
        "--- a/include/x.hpp\n+++ b/include/x.hpp\n@@ -1 +1,2 @@\n"
        "+#define JSON_USE_GLOBAL_UDLS 1\n+int fresh_namer();\n"
        "--- /dev/null\n+++ b/src/hasher.hpp\n@@ -0,0 +1 @@\n+struct H {};\n"
    )
    names = ["JSON_USE_GLOBAL_UDLS", "fresh_name", "hasher.hpp", "fmt::has_formatter"]
    # fresh_namer is not fresh_name; the header counts by the file the patch creates.
    assert recalled(patch, names) == ["JSON_USE_GLOBAL_UDLS", "hasher.hpp"]


def test_a_given_interface_reaches_the_executor_outside_the_issue():
    task = Task(
        id="t", image="img", problem_statement="Add a hasher.", eval_command="true",
        interface="class Hasher;",
    )  # fmt: skip
    prompt = task_prompt(task)
    issue = re.search(r"<issue>\s*([\s\S]*?)\s*</issue>", prompt).group(1)  # plugin's taskText
    assert issue == "Add a hasher."
    assert "<interface>\nclass Hasher;\n</interface>" in prompt
    plain = task.model_copy(update={"interface": ""})
    assert task_prompt(plain) == PROMPT.format(
        workdir="/testbed", problem_statement="Add a hasher."
    )


def test_give_interface_writes_the_noted_tasks(tmp_path):
    task = Task(id="t", image="img", problem_statement="p", eval_command="true")
    other = task.model_copy(update={"id": "u"})
    Manifest(version="v1", tasks=[task, other]).to_yaml(tmp_path / "m.yaml")
    (tmp_path / "notes.yaml").write_text("t: |\n  class Hasher;\n")
    out = tmp_path / "given.yaml"
    args = ["tasks", "give-interface", str(tmp_path / "m.yaml"), "--notes",
            str(tmp_path / "notes.yaml"), "--version", "v1-iface", "--out", str(out)]  # fmt: skip
    result = CliRunner().invoke(main, args)
    assert result.exit_code == 0, result.output
    given = Manifest.from_yaml(out)
    assert given.version == "v1-iface"
    assert [(t.id, t.interface) for t in given.tasks] == [("t", "class Hasher;\n")]


def test_unstated_error_prose_string_literals_flagged():
    gold = (
        "diff --git a/src/p.py b/src/p.py\n--- a/src/p.py\n+++ b/src/p.py\n@@ -1 +1,2 @@\n"
        '+raise ValueError("unexpected token with strict mode")\n'
        '+raise ValueError("stated error message")\n'
    )
    tests = (
        "diff --git a/tests/test_p.py b/tests/test_p.py\n--- a/tests/test_p.py\n+++ b/tests/test_p.py\n@@ -1 +1,2 @@\n"
        '+assert "unexpected token with strict mode" in str(err)\n'
        '+assert "stated error message" in str(err)\n'
    )
    t = Task(
        id="t",
        image="i",
        eval_command="run",
        gold_patch=gold,
        test_patch=tests,
        problem_statement='Should raise "stated error message" when invalid.',
    )
    assert new_string_literals(t) == ["unexpected token with strict mode"]
    got = new_names(t, lambda cmd: "STR:unexpected token with strict mode\n", include_strings=True)
    assert "STR:unexpected token with strict mode" in got
