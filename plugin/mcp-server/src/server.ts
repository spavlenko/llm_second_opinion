#!/usr/bin/env node
// Standalone stdio MCP server wrapping @llm-second-opinion/advisor-core.
// Works with Antigravity, Claude Code, Cursor, Codex, or any MCP client without external deps.
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, readFileSync, statSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";
import {
  type AdviceRecord,
  AdvisorClient,
  type AdvisorClientLike,
  type AdvisorRunConfig,
  AdvisorSession,
  EventWriter,
  type Level,
  type PromptSet,
  type PromptTexts,
} from "@llm-second-opinion/advisor-core";

const PROTOCOL_VERSION = "2024-11-05";
const SERVER_INFO = { name: "llm-second-opinion", version: "0.2.0" };
const MAX_FILE_BYTES = 2_000_000;
const SLOTS = ["executor_guidance", "consult_tool", "brief", "advisor_system", "advice_injection"] as const;

export interface JsonRpcRequest {
  jsonrpc: "2.0";
  id?: string | number | null;
  method: string;
  params?: Record<string, unknown>;
}

export interface JsonRpcResponse {
  jsonrpc: "2.0";
  id: string | number | null;
  result?: unknown;
  error?: { code: number; message: string };
}

export interface McpServerConfig {
  advisorUrl: string;
  advisorModel: string;
  apiKeyEnv: string | null;
  level: Level;
  surrogates: boolean;
  clarify: boolean;
  memory: boolean;
  maxConsults: number;
  requireTwoHypotheses: boolean;
  riskGate: boolean;
  localFinishGate: boolean;
  testCommand: string;
  workspace: string;
  promptsDir: string;
  promptSetName: string;
  eventsPath: string | null;
  adviceLogPath: string | null;
  taskId: string;
}

const TOOLS = [
  {
    name: "second_opinion_consult",
    description:
      "Ask a redacted, adversarial second-opinion advisor to falsify two competing hypotheses, check unforgeable telemetry, and propose a crucial experiment + two breakage probes. Never leaks repository code below L2 (L1.5 SKELETON optional).",
    inputSchema: {
      type: "object",
      properties: {
        question: { type: "string", description: "One specific falsification question comparing A vs B." },
        hypothesis_a: { type: "string", description: "Primary root-cause hypothesis and planned change." },
        hypothesis_b: { type: "string", description: "Strongest alternative root-cause hypothesis." },
        local_precedent: { type: "string", description: "How sibling functions/tests in this repo handle the case, with counts." },
        tried: { type: "string", description: "What you ran to reproduce the bug, expected vs actual, and what you ruled out." },
        hypothesis: { type: "string", description: "Optional single-hypothesis fallback when require_two_hypotheses is off." },
        task_summary: { type: "string", description: "Short summary of the bug or task (sets or updates session task context)." },
        latest_error: { type: "string", description: "Optional latest build or test failure output to attach as error telemetry." },
      },
      required: ["question"],
    },
  },
  {
    name: "second_opinion_record",
    description:
      "Record a local test run, edit, command outcome, or turn so the advisor sees unforgeable telemetry (Red->Green status, post-edit test check, diff footprint, friction count) and can evaluate risk/finish gates.",
    inputSchema: {
      type: "object",
      properties: {
        kind: { type: "string", enum: ["test_run", "edit", "command", "turn"] },
        command: { type: "string", description: "Command run (for test_run or command)." },
        output: { type: "string", description: "Command/test output (for test_run or command)." },
        failed: { type: "boolean", description: "Whether the command or test run failed." },
        path: { type: "string", description: "Edited file path (for edit)." },
        old_text: { type: "string", description: "Replaced text (for edit line count)." },
        new_text: { type: "string", description: "Replacement text (for edit line count)." },
        reasoning_tokens: { type: "number", description: "Optional single-turn reasoning token count (for turn)." },
        stopping: { type: "boolean", description: "Check local_finish_gate as if attempting to finish (for turn)." },
      },
      required: ["kind"],
    },
  },
  {
    name: "second_opinion_status",
    description: "Return current H-check telemetry, remaining consult budget, redaction level, and exposure stats.",
    inputSchema: { type: "object", properties: {} },
  },
];

export function loadPromptSet(promptsDir: string, name: string): PromptSet {
  const dir = resolve(promptsDir, name);
  const entries = SLOTS.map((slot) => {
    const file = resolve(dir, `${slot}.md`);
    if (!existsSync(file)) throw new Error(`missing prompt slot file: ${file}`);
    return [slot, readFileSync(file, "utf8").replace(/\r\n/g, "\n").trimEnd()] as const;
  });
  const texts = Object.fromEntries(entries) as unknown as PromptTexts;
  const canonical = JSON.stringify(
    Object.fromEntries(Object.entries(texts).sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))),
  );
  const hash = createHash("sha256").update(canonical).digest("hex").slice(0, 16);
  return { name, hash, texts };
}

export function configFromEnv(env: Record<string, string | undefined> = process.env): McpServerConfig {
  const here = dirname(fileURLToPath(import.meta.url));
  const defaultPromptsDir = resolve(here, "../../../prompts");
  const levelRaw = (env.LSO_LEVEL || "L1").toUpperCase();
  const level: Level = (["L0", "L1", "L2", "L3"].includes(levelRaw) ? levelRaw : "L1") as Level;
  const bool = (v: string | undefined, def: boolean) => (v === undefined ? def : !["0", "false", "no", "off"].includes(v.toLowerCase()));
  const apiKeyEnv = env.LSO_ADVISOR_API_KEY
    ? "LSO_ADVISOR_API_KEY"
    : env.ADVISOR_API_KEY
      ? "ADVISOR_API_KEY"
      : null;
  return {
    advisorUrl: env.LSO_ADVISOR_URL || env.ADVISOR_URL || "https://openrouter.ai/api/v1",
    advisorModel: env.LSO_ADVISOR_MODEL || "z-ai/glm-5.3",
    apiKeyEnv,
    level,
    surrogates: bool(env.LSO_SURROGATES, true),
    clarify: bool(env.LSO_CLARIFY, true),
    memory: bool(env.LSO_MEMORY, true),
    maxConsults: Math.max(1, Number(env.LSO_MAX_CONSULTS || 5) || 5),
    requireTwoHypotheses: bool(env.LSO_REQUIRE_TWO_HYPOTHESES, true),
    riskGate: bool(env.LSO_RISK_GATE, true),
    localFinishGate: bool(env.LSO_LOCAL_FINISH_GATE, true),
    testCommand: env.LSO_TEST_COMMAND || "pytest",
    workspace: resolve(env.LSO_WORKSPACE || process.cwd()),
    promptsDir: resolve(env.LSO_PROMPTS_DIR || defaultPromptsDir),
    promptSetName: env.LSO_PROMPT_SET || "check",
    eventsPath: env.LSO_EVENTS_PATH || null,
    adviceLogPath: env.LSO_ADVICE_LOG || null,
    taskId: env.LSO_TASK_ID || "local__workspace-0",
  };
}

export function buildRunConfig(cfg: McpServerConfig): AdvisorRunConfig {
  const prompts = loadPromptSet(cfg.promptsDir, cfg.promptSetName);
  const endpoint = {
    base_url: cfg.advisorUrl,
    model: cfg.advisorModel,
    reasoning_effort: null,
    api_key_env: cfg.apiKeyEnv,
    headers: {},
    header_env: {},
    temperature: null,
    top_p: null,
    sampling_seed: null,
  };
  return {
    schema_version: "1",
    run: {
      experiment: "mcp",
      arm: "H-check",
      task: cfg.taskId,
      seed: 0,
      config_hash: prompts.hash,
    },
    executor: endpoint,
    advisor_model: endpoint,
    advisor: {
      level: cfg.level,
      interventions: ["consult"],
      prompts: cfg.promptSetName,
      max_consults: cfg.maxConsults,
      max_answer_tokens: 8000,
      answer_target_words: 250,
      max_brief_tokens: 3000,
      field_target_words: 80,
      orient_after: 3,
      reserve_for_end: 0,
      clarify: cfg.clarify,
      memory: cfg.memory,
      report_gate: false,
      closing_report: false,
      experiment_report: false,
      come_back_turns: 0,
      stuck_report: false,
      risk_gate: cfg.riskGate,
      reasoning_stall_tokens: 12000,
      no_edit_stall_turns: 15,
      friction_window: 8,
      friction_failures: 3,
      post_edit_test_failures: 2,
      local_finish_gate: cfg.localFinishGate,
      require_two_hypotheses: cfg.requireTwoHypotheses,
      consult_fields: null,
      surrogates: cfg.surrogates,
      rules: {
        min_own_actions: 0,
        tool_cooldown_turns: 0,
        require_hypothesis: true,
        max_advice_code_lines: 5,
      },
      cooldown_turns: 0,
      periodic_every: null,
      stuck: { repeat_calls: 3, same_error: 3, no_diff_turns: 8 },
    },
    prompts,
    events_path: cfg.eventsPath || "/dev/null",
  };
}

export class McpAdvisorHandler {
  readonly session: AdvisorSession;
  private turn = 0;

  constructor(
    private readonly cfg: McpServerConfig,
    opts: { client?: AdvisorClientLike; env?: Record<string, string | undefined>; readFile?: (p: string) => string | null } = {},
  ) {
    const runCfg = buildRunConfig(cfg);
    const writer = cfg.eventsPath ? new EventWriter(cfg.eventsPath) : null;
    const client = opts.client ?? new AdvisorClient(runCfg.advisor_model, { env: opts.env ?? process.env });
    const readFile =
      opts.readFile ??
      ((relPath: string) => {
        try {
          const abs = resolve(cfg.workspace, relPath);
          if (!abs.startsWith(cfg.workspace)) return null;
          if (statSync(abs).size > MAX_FILE_BYTES) return null;
          return readFileSync(abs, "utf8");
        } catch {
          return null;
        }
      });
    this.session = new AdvisorSession({
      config: runCfg,
      emit: (e) => writer?.emit(e),
      client,
      readFile,
      testCommand: cfg.testCommand,
      log: cfg.adviceLogPath
        ? (r: AdviceRecord) => appendFileSync(cfg.adviceLogPath!, `${JSON.stringify(r)}\n`)
        : undefined,
    });
    this.session.turnStart(0);
  }

  async handle(req: JsonRpcRequest): Promise<JsonRpcResponse | null> {
    const id = req.id ?? null;
    if (req.method === "notifications/initialized" || req.method.startsWith("notifications/")) {
      return null;
    }
    try {
      if (req.method === "initialize") {
        return {
          jsonrpc: "2.0",
          id,
          result: {
            protocolVersion: PROTOCOL_VERSION,
            capabilities: { tools: {} },
            serverInfo: SERVER_INFO,
          },
        };
      }
      if (req.method === "ping") {
        return { jsonrpc: "2.0", id, result: {} };
      }
      if (req.method === "tools/list") {
        return { jsonrpc: "2.0", id, result: { tools: TOOLS } };
      }
      if (req.method === "tools/call") {
        const name = String(req.params?.name ?? "");
        const args = (req.params?.arguments ?? {}) as Record<string, unknown>;
        return { jsonrpc: "2.0", id, result: await this.callTool(name, args) };
      }
      return { jsonrpc: "2.0", id, error: { code: -32601, message: `Method not found: ${req.method}` } };
    } catch (e) {
      return { jsonrpc: "2.0", id, error: { code: -32603, message: (e as Error).message || String(e) } };
    }
  }

  private async callTool(name: string, args: Record<string, unknown>) {
    if (name === "second_opinion_status") {
      const payload = {
        level: this.cfg.level,
        surrogates: this.cfg.surrogates,
        clarify: this.cfg.clarify,
        model: this.cfg.advisorModel,
        test_command: this.cfg.testCommand,
        consults_left: this.session.engine.consultsLeft,
        role_map_size: this.session.roles.size,
        telemetry: this.session.formatTelemetry(),
      };
      return { content: [{ type: "text", text: JSON.stringify(payload, null, 2) }] };
    }
    if (name === "second_opinion_record") {
      const kind = String(args.kind ?? "");
      if (kind === "turn") {
        this.turn += 1;
        this.session.turnStart(this.turn);
        if (typeof args.reasoning_tokens === "number") {
          this.session.note("", "", args.reasoning_tokens);
        }
        const finishGate = args.stopping ? this.session.localFinishGate(true) : null;
        const riskGate = this.session.riskGate();
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                { telemetry: this.session.formatTelemetry(), risk_gate: riskGate, finish_gate: finishGate },
                null,
                2,
              ),
            },
          ],
        };
      }
      if (kind === "edit") {
        this.session.observe({
          name: "edit",
          args: {
            path: String(args.path ?? "unknown"),
            oldText: String(args.old_text ?? ""),
            newText: String(args.new_text ?? ""),
          },
          result: "ok",
          isError: false,
        });
      } else if (kind === "test_run") {
        this.session.observe({
          name: "bash",
          args: { command: String(args.command ?? this.cfg.testCommand) },
          result: String(args.output ?? ""),
          isError: Boolean(args.failed),
        });
      } else if (kind === "command") {
        this.session.observe({
          name: "bash",
          args: { command: String(args.command ?? "cmd") },
          result: String(args.output ?? ""),
          isError: Boolean(args.failed),
        });
      } else {
        return { content: [{ type: "text", text: `Unknown record kind: ${kind}` }], isError: true };
      }
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({ telemetry: this.session.formatTelemetry(), risk_gate: this.session.riskGate() }, null, 2),
          },
        ],
      };
    }
    if (name === "second_opinion_consult") {
      if (typeof args.task_summary === "string" && args.task_summary.trim()) {
        this.session.setTask(args.task_summary.trim());
      }
      if (typeof args.latest_error === "string" && args.latest_error.trim()) {
        this.session.observe({
          name: "bash",
          args: { command: this.cfg.testCommand },
          result: args.latest_error,
          isError: true,
        });
      }
      const res = await this.session.consultTool({
        question: String(args.question ?? ""),
        tried: typeof args.tried === "string" ? args.tried : undefined,
        hypothesis: typeof args.hypothesis === "string" ? args.hypothesis : undefined,
        hypothesis_a: typeof args.hypothesis_a === "string" ? args.hypothesis_a : undefined,
        hypothesis_b: typeof args.hypothesis_b === "string" ? args.hypothesis_b : undefined,
        local_precedent: typeof args.local_precedent === "string" ? args.local_precedent : undefined,
      });
      if (res.advice) this.session.applied(res.advice);
      return { content: [{ type: "text", text: res.text }] };
    }
    return { content: [{ type: "text", text: `Unknown tool: ${name}` }], isError: true };
  }
}

async function main(): Promise<void> {
  const handler = new McpAdvisorHandler(configFromEnv());
  const rl = createInterface({ input: process.stdin, crlfDelay: Number.POSITIVE_INFINITY });
  for await (const line of rl) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    try {
      const req = JSON.parse(trimmed) as JsonRpcRequest;
      const resp = await handler.handle(req);
      if (resp) process.stdout.write(`${JSON.stringify(resp)}\n`);
    } catch (e) {
      const err: JsonRpcResponse = {
        jsonrpc: "2.0",
        id: null,
        error: { code: -32700, message: `Parse error: ${(e as Error).message}` },
      };
      process.stdout.write(`${JSON.stringify(err)}\n`);
    }
  }
}

const isEntrypoint = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isEntrypoint) {
  void main();
}
