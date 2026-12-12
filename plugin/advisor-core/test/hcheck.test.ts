import { describe, expect, it } from "vitest";
import type { AdvisorClientLike, Completion } from "../src/client.js";
import { AdvisorSession, FINISH_GATE_MAX, parseClarify } from "../src/session.js";
import { promptSet, runConfig, validateEvent } from "./helpers.js";

function stubClient(answers: string[]): { client: AdvisorClientLike; sent: { system: string; user: string }[] } {
  const sent: { system: string; user: string }[] = [];
  const client: AdvisorClientLike = {
    async complete(req): Promise<Completion> {
      sent.push({ system: req.system, user: req.user });
      const text = answers.shift() ?? "1. None\n2. Run check\n3. Probe 1 & 2";
      return {
        text,
        outputTokens: 40,
        cachedTokens: 0,
        latencyMs: 5,
        promptTokens: 100,
        reasoningTokens: 0,
        finishReason: "stop",
      };
    },
  };
  return { client, sent };
}

const bash = (command: string, result: string, isError = false) => ({
  name: "bash",
  args: { command },
  result,
  isError,
});

describe("H-check v2 (risk_gate, local_finish_gate, telemetry, two-hypothesis, skeleton)", () => {
  it("allows immediate $0 finish when Red->Green and post-edit tests pass", () => {
    const events: unknown[] = [];
    const { client, sent } = stubClient([]);
    const session = new AdvisorSession({
      config: runConfig(
        {
          level: "L1",
          interventions: ["consult"],
          risk_gate: true,
          local_finish_gate: true,
          require_two_hypotheses: true,
          reserve_for_end: 0,
        },
        promptSet("check"),
      ),
      emit: (e) => events.push({ schema_version: "1", seq: events.length, ts: 0, ...e }),
      client,
    });
    session.setTask("Fix empty header parsing.");
    session.turnStart(0);
    // Red reproduction
    session.observe(bash("pytest tests/test_hdr.py", "FAILED tests/test_hdr.py::test_empty", true));
    // Edit file
    session.observe({
      name: "edit",
      args: { path: "src/hdr.py", oldText: "return None", newText: "if not data:\n    return ''\nreturn data" },
      result: "ok",
      isError: false,
    });
    // Attempting to stop before running /opt/lso/run-tests is blocked
    const blocked = session.localFinishGate(true);
    expect(blocked).toContain("/opt/lso/run-tests");
    expect(blocked).toContain("Red -> Green");

    // Now run /opt/lso/run-tests and pass (Green!)
    session.observe(bash("/opt/lso/run-tests", "=== 12 passed in 0.2s ===", false));
    expect(session.localFinishGate(true)).toBeNull();
    expect(session.riskGate()).toBeNull();
    expect(sent).toHaveLength(0);
  });

  it("caps local_finish_gate blocks at FINISH_GATE_MAX", () => {
    const { client } = stubClient([]);
    const session = new AdvisorSession({
      config: runConfig({ interventions: ["consult"], local_finish_gate: true, reserve_for_end: 0 }, promptSet("check")),
      emit: () => {},
      client,
    });
    session.turnStart(0);
    for (let i = 0; i < FINISH_GATE_MAX; i++) {
      expect(session.localFinishGate(true)).not.toBeNull();
    }
    expect(session.localFinishGate(true)).toBeNull();
  });

  it("arms risk_gate on reasoning stall, search stall, friction burst, and repeated post-edit test failures", () => {
    const { client } = stubClient([]);

    // 1. Reasoning stall
    const s1 = new AdvisorSession({
      config: runConfig(
        { interventions: ["consult"], risk_gate: true, reasoning_stall_tokens: 12000, reserve_for_end: 0 },
        promptSet("check"),
      ),
      emit: () => {},
      client,
    });
    s1.turnStart(1);
    s1.note("Still thinking...", "", 12500);
    expect(s1.riskGate()).toContain("reasoning stall");

    // 2. Search stall (>15 turns without edit)
    const s2 = new AdvisorSession({
      config: runConfig(
        { interventions: ["consult"], risk_gate: true, no_edit_stall_turns: 15, reserve_for_end: 0 },
        promptSet("check"),
      ),
      emit: () => {},
      client,
    });
    s2.turnStart(14);
    expect(s2.riskGate()).toBeNull();
    s2.turnStart(15);
    expect(s2.riskGate()).toContain("search stall");

    // 3. Execution friction (3 failed calls in last 8)
    const s3 = new AdvisorSession({
      config: runConfig(
        { interventions: ["consult"], risk_gate: true, friction_window: 8, friction_failures: 3, reserve_for_end: 0 },
        promptSet("check"),
      ),
      emit: () => {},
      client,
    });
    s3.turnStart(2);
    s3.observe(bash("pytest -k a", "err", true));
    s3.observe(bash("pytest -k b", "err", true));
    expect(s3.riskGate()).toBeNull();
    s3.observe(bash("pytest -k c", "err", true));
    expect(s3.riskGate()).toContain("execution friction");

    // 4. Consecutive post-edit run-tests failures (2)
    const s4 = new AdvisorSession({
      config: runConfig(
        {
          interventions: ["consult"],
          risk_gate: true,
          friction_failures: 0,
          post_edit_test_failures: 2,
          reserve_for_end: 0,
        },
        promptSet("check"),
      ),
      emit: () => {},
      client,
    });
    s4.turnStart(3);
    s4.observe({ name: "edit", args: { path: "a.py", oldText: "x", newText: "y" }, result: "ok", isError: false });
    s4.observe(bash("/opt/lso/run-tests", "=== 1 failed in 0.1s ===", false));
    expect(s4.riskGate()).toBeNull();
    s4.observe(bash("/opt/lso/run-tests", "=== 1 failed in 0.1s ===", false));
    expect(s4.riskGate()).toContain("repeated test failures");
  });

  it("enforces two-hypothesis consult args, injects unforgeable telemetry, and validates events", async () => {
    const events: unknown[] = [];
    const { client, sent } = stubClient([
      "1. None\n2. Run pytest -k edge: if X -> A; if Y -> B.\n3. Probe empty input and unicode.",
    ]);
    const session = new AdvisorSession({
      config: runConfig(
        {
          level: "L1",
          interventions: ["consult"],
          risk_gate: true,
          require_two_hypotheses: true,
          reserve_for_end: 0,
        },
        promptSet("check"),
      ),
      emit: (e) => events.push({ schema_version: "1", seq: events.length, ts: 0, ...e }),
      client,
    });
    session.setTask("Parser fails on trailing comma.");
    session.turnStart(2);
    session.observe({ name: "edit", args: { path: "src/secret_parser.py", oldText: "a\nb", newText: "a\nb\nc" }, result: "ok", isError: false });
    session.observe(bash("/opt/lso/run-tests", "FAILED tests/test_p.py::test_comma\n=== 1 failed in 0.1s ===", false));

    // Missing hypothesis_b / local_precedent -> refused
    const refused = await session.consultTool({
      question: "Which cause is right?",
      hypothesis_a: "The lexer skips the trailing comma token prematurely",
    });
    expect(refused.advice).toBeNull();
    expect(refused.text).toContain("hypothesis_b");

    // Complete 2-hypothesis consult -> accepted, includes unforgeable telemetry, zero raw paths in telemetry
    const ok = await session.consultTool({
      question: "Which experiment separates lexer vs parser?",
      hypothesis_a: "The lexer drops trailing comma tokens before parser sees them",
      hypothesis_b: "The parser expects a closing bracket and rejects comma in strict mode",
      local_precedent: "3 of 4 sibling parsers accept trailing commas",
      tried: "Ran pytest on test_comma and observed SyntaxError",
    });
    expect(ok.advice).not.toBeNull();
    expect(sent).toHaveLength(1);
    const brief = sent[0]!.user;
    expect(brief).toContain("Repro Red->Green: NO");
    expect(brief).toContain("Latest post-edit check: TESTS_FAILED (1 failing)");
    expect(brief).toContain("Diff footprint: 1 file(s) edited (+3 / -2 lines)");
    expect(brief).not.toContain("secret_parser.py");
    for (const ev of events) expect(validateEvent(ev), JSON.stringify(validateEvent.errors)).toBe(true);
  });

  it("supports L1.5 SKELETON clarify follow-up with surrogates", async () => {
    const { client } = stubClient([
      "SKELETON src/module_1.py",
      "1. None\n2. Test branch A vs B.\n3. Probe null input and empty list.",
    ]);
    const session = new AdvisorSession({
      config: runConfig(
        {
          level: "L1",
          interventions: ["consult"],
          clarify: true,
          surrogates: true,
          reserve_for_end: 0,
        },
        promptSet("check"),
      ),
      emit: () => {},
      client,
      readFile: (path) =>
        path === "src/real_engine.py"
          ? [
              "class SecretEngine:",
              "    def compute_secret(self, payload):",
              "        secret_key = payload + 1",
              "        if payload > 0:",
              "            return secret_key",
              "        return 0",
            ].join("\n")
          : null,
    });
    expect(parseClarify("SKELETON src/foo.py")).toEqual({ kind: "skeleton", path: "src/foo.py" });
    // Register surrogate for src/real_engine.py
    const surrPath = session.roles.placeholder("src/real_engine.py", "file");
    const follow = session.followupText({ kind: "skeleton", path: surrPath });
    expect(follow).toContain("structural skeleton");
    expect(follow).toContain("class ");
    expect(follow).toContain("def ");
    expect(follow).toContain("if ");
    expect(follow).not.toContain("SecretEngine");
    expect(follow).not.toContain("compute_secret");
    expect(follow).not.toContain("secret_key");
  });

  it("reports truthful disk diff and local shell verification when hasTestCommand is false", () => {
    const { client } = stubClient([]);
    const session = new AdvisorSession({
      config: runConfig({ level: "L1", interventions: ["consult"], reserve_for_end: 0 }, promptSet("check")),
      emit: () => {},
      client,
      hasTestCommand: false,
    });
    session.turnStart(1);
    expect(session.formatTelemetry()).toContain("NO_WORKSPACE_EDITS_YET");
    expect(session.formatTelemetry()).not.toContain("Repro Red->Green:");

    // Simulate a bash command creating a 12-line script on disk
    const modified = session.noteWorkspaceDiff({ files: ["solve.py"], addedLines: 12, removedLines: 0 });
    expect(modified).toBe(true);
    session.observe(bash("cat << 'EOF' > solve.py\n...\nEOF", "", false), true);
    expect(session.formatTelemetry()).toContain("Diff footprint: 1 file(s) edited (+12 / -0 lines)");
    expect(session.formatTelemetry()).toContain("NOT_RUN_SINCE_LAST_EDIT");

    // Next bash command runs verification without modifying files and exits 0
    const modified2 = session.noteWorkspaceDiff({ files: ["solve.py"], addedLines: 12, removedLines: 0 });
    expect(modified2).toBe(false);
    session.observe(bash("python3 solve.py", "ALL OK", false), false);
    const telem = session.formatTelemetry();
    expect(telem).toContain("Latest post-edit check: LOCAL_CMD_OK");
    expect(telem).toContain("Local shell verification: LAST_CMD_OK");
  });
});
