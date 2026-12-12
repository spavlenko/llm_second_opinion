import { describe, expect, it } from "vitest";
import {
  buildOrTestFailure,
  runsTests,
  callSignature,
  editsFiles,
  errorLocations,
  errorSignature,
  errorText,
  failingTests,
  testRun,
} from "../src/observe.js";

const CTEST_FAIL = `Test project /build
1/3 Test #1: test-unicode1 ....................   Passed    0.02 sec
2/3 Test #2: test-conversions .................***Failed    0.31 sec
3/3 Test #3: test-regression ..................***Exception: SegFault  0.01 sec

33% tests passed, 2 tests failed out of 3

The following tests FAILED:
\t  2 - test-conversions (Failed)
\t  3 - test-regression (SEGFAULT)
Errors while running CTest
Command exited with code 8`;

const bash = (command: string, result: string, isError = false) => ({ name: "bash", args: { command }, result, isError });

describe("observations", () => {
  it("recognises a failing test run and its failing tests", () => {
    const run = testRun(bash("/opt/lso/run-tests 2>&1 | tail -40", CTEST_FAIL));
    expect(run).toEqual({ failed: true, failedTests: ["test-conversions", "test-regression"], buildFailed: false });
  });

  it("a passing run and a build failure", () => {
    expect(testRun(bash("/opt/lso/run-tests", "100% tests passed, 0 tests failed out of 3"))?.failed).toBe(false);
    const out = "run-tests: build failed; last lines of /tmp/build.log:\nfoo.cpp:3:1: error: x";
    expect(testRun(bash("/opt/lso/run-tests", out))).toMatchObject({ failed: true, buildFailed: true });
  });

  it("only running the test script is a test run, not reading it", () => {
    for (const c of ["/opt/lso/run-tests", "cd /testbed && timeout 900 /opt/lso/run-tests 2>&1 | tail -40", "bash /opt/lso/run-tests", "(/opt/lso/run-tests)"])
      expect(runsTests(c), c).toBe(true);
    for (const c of ["cat /opt/lso/run-tests", "sed -n 1,40p /opt/lso/run-tests", "grep build /opt/lso/run-tests; ls"]) expect(runsTests(c), c).toBe(false);
    const script = "# comment\necho \"run-tests: build failed; last lines of /tmp/build.log:\"";
    expect(testRun(bash("cat /opt/lso/run-tests", script))).toBeNull();
  });

  it("the latest build or test failure: test runs and failed builds, not greps that match nothing", () => {
    expect(buildOrTestFailure(bash("/opt/lso/run-tests | tail", CTEST_FAIL))).toBe(true);
    expect(buildOrTestFailure(bash("g++ -std=c++17 /tmp/t.cpp -o /tmp/t", "t.cpp:4:1: error: x", true))).toBe(true);
    expect(buildOrTestFailure(bash("grep -n foo src/a.hpp", "", true))).toBe(false);
    expect(buildOrTestFailure({ name: "read", args: { path: "x.hpp" }, result: "ENOENT", isError: true })).toBe(false);
    expect(buildOrTestFailure(bash("cat /opt/lso/run-tests", "run-tests: build failed"))).toBe(false);
  });

  it("other commands are not test runs", () => {
    expect(testRun(bash("make test", CTEST_FAIL))).toBeNull();
    expect(testRun({ name: "read", args: { path: "/opt/lso/run-tests" }, result: "", isError: false })).toBeNull();
  });

  it("failing tests from the per-test lines alone", () => {
    expect(failingTests("Test #7: test-foo ......***Failed  1.0 sec")).toEqual(["test-foo"]);
  });

  it("error text: error lines, else the last lines; never the exit status", () => {
    const out = "building\nsrc/a.cpp:10:5: error: no member named 'x'\nnote: here\nCommand exited with code 2";
    expect(errorText(out)).toBe("src/a.cpp:10:5: error: no member named 'x'");
    expect(errorText("one\ntwo\nthree\nfour\nCommand exited with code 1")).toBe("two\nthree\nfour");
  });

  it("error signatures ignore numbers and whitespace", () => {
    expect(errorSignature("a.cpp:10:5: error: bad  thing")).toBe(errorSignature("a.cpp:12:7: error: bad thing"));
    expect(errorSignature("a.cpp:10: error: bad")).not.toBe(errorSignature("a.cpp:10: error: worse"));
  });

  it("call signatures do not depend on argument order", () => {
    const a = { name: "read", args: { path: "x", limit: 5 }, result: "", isError: false };
    const b = { name: "read", args: { limit: 5, path: "x" }, result: "other", isError: false };
    expect(callSignature(a)).toBe(callSignature(b));
  });

  it("file edits: edit and write tools, in-place shell edits, not failed calls", () => {
    expect(editsFiles({ name: "edit", args: {}, result: "", isError: false })).toBe(true);
    expect(editsFiles({ name: "edit", args: {}, result: "", isError: true })).toBe(false);
    expect(editsFiles(bash("sed -i 's/a/b/' x.cpp", ""))).toBe(true);
    expect(editsFiles(bash("cat x.cpp > /dev/null 2>&1", ""))).toBe(false);
  });

  it("locations in compiler and test output", () => {
    const out = "include/x/y.hpp:120:9: error: e\n/testbed/tests/t.cpp(44): FAILED\ninclude/x/y.hpp:120:9: note";
    expect(errorLocations(out)).toEqual([
      { path: "include/x/y.hpp", line: 120 },
      { path: "/testbed/tests/t.cpp", line: 44 },
    ]);
  });

  it("recognises pytest failures, summary lines, and collection errors even behind tail/tee", () => {
    const pyFail = [
      "tests/test_parser.py::TestCodec::test_empty FAILED",
      "=========================== short test summary info ============================",
      "FAILED tests/test_parser.py::TestCodec::test_empty - AssertionError: boom",
      "FAILED tests/test_parser.py::test_unicode - ValueError: bad",
      "========================= 2 failed, 14 passed in 0.42s =========================",
    ].join("\n");
    const run = testRun(bash("/opt/lso/run-tests 2>&1 | tee /tmp/out.log | tail -40", pyFail));
    expect(run).toEqual({
      failed: true,
      failedTests: ["tests/test_parser.py::TestCodec::test_empty", "tests/test_parser.py::test_unicode"],
      buildFailed: false,
    });

    const summaryOnly = "=== 1 failed, 9 passed in 0.12s ===";
    expect(testRun(bash("/opt/lso/run-tests | tail -1", summaryOnly))).toMatchObject({ failed: true, buildFailed: false });

    const passing = "=== 12 passed in 0.35s ===";
    expect(testRun(bash("/opt/lso/run-tests", passing))).toEqual({ failed: false, failedTests: [], buildFailed: false });

    const collectErr = "ERROR collecting tests/test_mod.py\nSyntaxError: invalid syntax\nInterrupted: 1 error during collection";
    expect(testRun(bash("/opt/lso/run-tests | tail -20", collectErr))).toMatchObject({ failed: true, buildFailed: true });
  });

  it("extracts Python and Go locations from tracebacks and test output", () => {
    const out = [
      '  File "src/pkg/parser.py", line 88, in parse',
      "src/pkg/lexer.py:19: AssertionError",
      "internal/store/cache.go:204: unexpected EOF",
    ].join("\n");
    expect(errorLocations(out)).toEqual([
      { path: "src/pkg/lexer.py", line: 19 },
      { path: "internal/store/cache.go", line: 204 },
      { path: "src/pkg/parser.py", line: 88 },
    ]);
  });
});
