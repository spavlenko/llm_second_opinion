"""SWE-bench-Live (Python) support: import, pytest grading, the executor prompt."""

import numpy as np

from llm_second_opinion.adapters.pi import BUILD_NOTE, task_prompt
from llm_second_opinion.pipeline.candidates import Candidate
from llm_second_opinion.pipeline.swe_bench_live import to_candidate
from llm_second_opinion.pipeline.validate import PYTEST_ENVIRONMENT, eval_command
from llm_second_opinion.tasks import Task
from llm_second_opinion.testlogs import pytest

TEST_PATCH = """diff --git a/tests/test_a.py b/tests/test_a.py
--- a/tests/test_a.py
+++ b/tests/test_a.py
@@ -1 +1 @@
-x
+y
diff --git a/test/layout/devflow_test.py b/test/layout/devflow_test.py
new file mode 100644
--- /dev/null
+++ b/test/layout/devflow_test.py
@@ -0,0 +1 @@
+z
diff --git a/tests/data/expected/out.py b/tests/data/expected/out.py
new file mode 100644
--- /dev/null
+++ b/tests/data/expected/out.py
@@ -0,0 +1 @@
+w
"""


def test_a_live_row_becomes_a_candidate():
    row = {
        "instance_id": "o__r-7", "repo": "o/r", "pull_number": "7", "base_commit": "abc",
        "problem_statement": "Bug\r\nbody", "test_patch": TEST_PATCH, "patch": "fix",
        "FAIL_TO_PASS": np.array(["t::b", "t::a"]), "PASS_TO_PASS": np.array([]),
        "difficulty": {"files": 1, "hunks": 1, "lines": 3}, "hints_text": "the fix is ...",
    }  # fmt: skip
    c = to_candidate(row)
    assert (c.number, c.repo, c.gold_patch) == (7, "o/r", "fix")
    assert c.problem_statement == "Bug\nbody" and "fix is" not in c.problem_statement
    assert c.fail_to_pass == ["t::a", "t::b"] and c.difficulty == "3 lines"


def test_pytest_tasks_run_the_test_patch_files():
    c = Candidate(id="x", repo="o/r", number=1, base_commit="b", problem_statement="",
                  test_patch=TEST_PATCH, gold_patch="", fail_to_pass=["t"])  # fmt: skip
    assert eval_command(c, "pytest") == (
        "/opt/lso/run-tests test/layout/devflow_test.py tests/test_a.py"
    )
    assert eval_command(c, "ctest") == "/opt/lso/run-tests"


def test_pytest_summary_lines():
    log = "\n".join([  # noqa: FLY002
        "tests/a.py::test_x PASSED  [ 50%]",  # progress line, not the summary
        "PASSED tests/a.py::test_x[1 2]",
        "FAILED tests/a.py::t - assert 1 == 2",
        "PASSED tests/b.py::u",
        "ERROR tests/b.py::u - teardown failed",
        "SKIPPED [1] tests/a.py:3: why",
        "XFAIL tests/a.py::v - reason",
    ])  # fmt: skip
    assert pytest(log) == {
        "tests/a.py::test_x[1 2]": "passed",
        "tests/a.py::t": "failed",
        "tests/b.py::u": "failed",
        "tests/a.py::v": "skipped",
    }


def test_the_environment_note_replaces_the_build_sentence():
    task = Task(id="t", image="i", problem_statement="Bug", eval_command="x",
                environment=PYTEST_ENVIRONMENT)  # fmt: skip
    prompt = task_prompt(task)
    assert BUILD_NOTE not in prompt and "runs pytest" in prompt
    assert BUILD_NOTE in task_prompt(task.model_copy(update={"environment": ""}))
