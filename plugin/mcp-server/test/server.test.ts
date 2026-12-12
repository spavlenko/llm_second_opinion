import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import type { AdvisorClientLike, Completion } from "@llm-second-opinion/advisor-core";
import { McpAdvisorHandler, type McpServerConfig } from "../src/server.js";

function stubClient(answers: string[]): { client: AdvisorClientLike; sent: string[] } {
  const sent: string[] = [];
  const client: AdvisorClientLike = {
    async complete(req): Promise<Completion> {
      sent.push(req.user);
      return {
        text: answers.shift() ?? "1. None\n2. Run edge check\n3. Probe null & empty.",
        outputTokens: 30,
        cachedTokens: 0,
        latencyMs: 5,
        promptTokens: 80,
        reasoningTokens: 0,
        finishReason: "stop",
      };
    },
  };
  return { client, sent };
}

function testConfig(): McpServerConfig {
  return {
    advisorUrl: "http://127.0.0.1:9/v1",
    advisorModel: "z-ai/glm-5.3",
    apiKeyEnv: null,
    level: "L1",
    surrogates: true,
    clarify: true,
    memory: true,
    maxConsults: 5,
    requireTwoHypotheses: true,
    riskGate: true,
    localFinishGate: true,
    testCommand: "pnpm test",
    workspace: "/tmp",
    promptsDir: resolve(import.meta.dirname, "../../../prompts"),
    promptSetName: "check",
    eventsPath: null,
    adviceLogPath: null,
    taskId: "acme__secretrepo-42",
  };
}

describe("MCP server (advisor-core wrapper)", () => {
  it("handles initialize, tools/list, record, status, and redacted consult with telemetry", async () => {
    const { client, sent } = stubClient([
      "1. None\n2. Run pnpm test -k empty: if X -> A; if Y -> B.\n3. Probe empty buffer and unicode.",
    ]);
    const handler = new McpAdvisorHandler(testConfig(), { client });

    const init = await handler.handle({ jsonrpc: "2.0", id: 1, method: "initialize" });
    expect(init?.result).toMatchObject({ serverInfo: { name: "llm-second-opinion" } });

    const list = await handler.handle({ jsonrpc: "2.0", id: 2, method: "tools/list" });
    const names = ((list?.result as { tools: { name: string }[] }).tools).map((t) => t.name);
    expect(names).toEqual(["second_opinion_consult", "second_opinion_record", "second_opinion_status"]);

    // Record a Red test failure, an edit, and a failing post-edit test run
    await handler.handle({
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: { name: "second_opinion_record", arguments: { kind: "test_run", command: "pnpm test", output: "FAILED tests/t.py::test_x", failed: true } },
    });
    await handler.handle({
      jsonrpc: "2.0",
      id: 4,
      method: "tools/call",
      params: { name: "second_opinion_record", arguments: { kind: "edit", path: "src/secret_core.ts", old_text: "a", new_text: "a\nb" } },
    });

    // Stopping before running pnpm test triggers local_finish_gate with configured command
    const stopCheck = await handler.handle({
      jsonrpc: "2.0",
      id: 5,
      method: "tools/call",
      params: { name: "second_opinion_record", arguments: { kind: "turn", stopping: true } },
    });
    const stopJson = JSON.parse((stopCheck?.result as { content: { text: string }[] }).content[0]!.text);
    expect(stopJson.finish_gate).toContain("pnpm test");

    // Consult through MCP: redacts project/identifiers and includes telemetry
    const consult = await handler.handle({
      jsonrpc: "2.0",
      id: 6,
      method: "tools/call",
      params: {
        name: "second_opinion_consult",
        arguments: {
          task_summary: "secretrepo crashes in parse_secret_token() on empty input",
          question: "Which check separates A vs B?",
          hypothesis_a: "The lexer skips zero-length payloads before parser sees them",
          hypothesis_b: "The parser dereferences empty slice when buffer is empty",
          local_precedent: "4 of 5 sibling decoders return empty string on empty input",
          tried: "Ran pnpm test and observed failure on empty case",
        },
      },
    });
    const reply = (consult?.result as { content: { text: string }[] }).content[0]!.text;
    expect(reply).toContain("Run pnpm test -k empty");
    expect(sent).toHaveLength(1);
    expect(sent[0]).toContain("Diff footprint: 1 file(s) edited (+2 / -1 lines)");
    expect(sent[0]).not.toContain("secretrepo");
    expect(sent[0]).not.toContain("parse_secret_token");
    expect(sent[0]).not.toContain("secret_core.ts");

    // Status reflects updated budget
    const status = await handler.handle({
      jsonrpc: "2.0",
      id: 7,
      method: "tools/call",
      params: { name: "second_opinion_status", arguments: {} },
    });
    const st = JSON.parse((status?.result as { content: { text: string }[] }).content[0]!.text);
    expect(st.consults_left).toBe(4);
    expect(st.test_command).toBe("pnpm test");
  });
});
