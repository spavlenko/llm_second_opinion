from llm_second_opinion.pipeline.interface import candidates, lookup_command, new_names, qualified
from llm_second_opinion.tasks import Task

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
