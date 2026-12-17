// The advisor as a pi extension: reads advisor.json, registers the consult tool, feeds pi's
// lifecycle events to advisor-core, and injects the advice it returns.
//
// - Executor guidance (`executor_guidance` slot) is appended to pi's system prompt in
//   `before_agent_start` (systemPromptOptions.appendSystemPrompt).
// - The plan review runs in that same handler, before the first model call; its advice is the
//   handler's custom message, which pi adds to the context next to the prompt.
// - Consult tool: the advice is the tool result.
// - Harness triggers (orient, before_done, stuck, on_test_failure, periodic) are checked in
//   `turn_end`; their advice is a custom message entry appended at that boundary, with
//   `continue: true` so the model sees it in its next request even if the turn would have ended
//   the run. A turn whose assistant message has no tool calls is the executor stopping, which is
//   when before_done fires (and its continuation gives the executor one more turn).
// - report_gate: while the executor has filed no report with the consult tool, `tool_call`
//   blocks its edits, and the block reason asks for the report.
// - closing_report: when the executor stops with edits it has not reported, it is sent back
//   once (a custom message, `continue: true`) to file a closing report with the consult tool.
// - come_back_turns: the same way, it is asked to report after that many turns without one, or
//   sent back once when it stops without ever having reported.
// - stuck_report: after a burst of failed tool calls, `tool_call` blocks every call but the
//   consult tool (a few at most), and the block reason asks for a report.
// - orient, if it has not fired by the executor's first edit, fires in `tool_call` for that
//   edit: the edit is blocked, and the block reason (the tool result) carries the advice and asks
//   the executor to re-issue the edit if it still fits.
//
// Environment: LSO_ADVISOR_CONFIG (default /run/advisor.json); LSO_ADVISOR_BASE_URL overrides the
// advisor endpoint's base_url (the host as the container reaches it); LSO_ADVICE_LOG, if set, is a
// JSONL file with every consult in full (messages sent, advice received and injected).
import { appendFileSync, existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { relative, resolve } from "node:path";
import type { ExtensionAPI, ExtensionContext, ToolResultEvent } from "@earendil-works/pi-coding-agent";
import {
  type AdviceRecord,
  AdvisorClient,
  AdvisorSession,
  CONSULT_TOOL,
  EventWriter,
  isAdvisorArm,
  loadRunConfig,
  TEST_COMMAND,
  type WorkspaceDiff,
} from "@llm-second-opinion/advisor-core";
import { Type } from "typebox";

export const DEFAULT_CONFIG = "/run/advisor.json";
/** customType of the messages that carry advice into pi's context. */
export const ADVICE_MESSAGE = "lso-advice";
/** Leads the tool result of the first edit when orient holds it for advice. */
export const EDIT_HELD =
  "This edit was not applied: the advisor reviewed your findings before your first change. " +
  "Read the advice, then re-issue the edit if it still fits.";
const MAX_FILE_BYTES = 2_000_000;

type Env = Record<string, string | undefined>;

// Same pattern as agents/pi/toolcall-nudge.ts.
const TEXT_TOOL_CALL = /<tool_call>|<function=[\w.-]+>/;
const THINKING_ECHO_MIN_CHARS = 2000;
const SNAPSHOT_MAX_FILES = 4000;
const SNAPSHOT_MAX_TEXT_BYTES = 512_000;
const SKIP_DIRS = new Set([".git", "node_modules", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache"]);

interface FileEntry {
  sig: string;
  lines: number;
}

function scanWorkspace(root: string): Map<string, FileEntry> {
  const out = new Map<string, FileEntry>();
  const walk = (dir: string, depth: number) => {
    if (depth > 5 || out.size >= SNAPSHOT_MAX_FILES) return;
    let entries;
    try {
      entries = readdirSync(dir, { withFileTypes: true });
    } catch {
      return;
    }
    for (const ent of entries) {
      if (out.size >= SNAPSHOT_MAX_FILES) break;
      if (SKIP_DIRS.has(ent.name)) continue;
      const full = resolve(dir, ent.name);
      if (ent.isDirectory()) {
        walk(full, depth + 1);
      } else if (ent.isFile()) {
        try {
          const st = statSync(full);
          const rel = relative(root, full);
          let lines = 0;
          if (st.size > 0 && st.size <= SNAPSHOT_MAX_TEXT_BYTES) {
            const buf = readFileSync(full);
            if (!buf.includes(0)) {
              for (let i = 0; i < buf.length; i++) if (buf[i] === 10) lines++;
              if (buf[buf.length - 1] !== 10) lines++;
            }
          }
          out.set(rel, { sig: `${st.size}:${Math.floor(st.mtimeMs)}`, lines });
        } catch {
          // ignore transient files
        }
      }
    }
  };
  walk(root, 0);
  return out;
}

function diffWorkspace(base: Map<string, FileEntry>, cur: Map<string, FileEntry>): WorkspaceDiff {
  const files: string[] = [];
  let addedLines = 0;
  let removedLines = 0;
  for (const [rel, entry] of cur) {
    const prev = base.get(rel);
    if (!prev) {
      files.push(rel);
      addedLines += entry.lines;
    } else if (prev.sig !== entry.sig) {
      files.push(rel);
      if (entry.lines >= prev.lines) addedLines += entry.lines - prev.lines;
      else removedLines += prev.lines - entry.lines;
    }
  }
  for (const [rel, prev] of base) {
    if (!cur.has(rel)) {
      files.push(rel);
      removedLines += prev.lines;
    }
  }
  return { files, addedLines, removedLines };
}

export default function advisorExtension(pi: ExtensionAPI, env: Env = process.env): void {
  const config = loadRunConfig(env.LSO_ADVISOR_CONFIG || DEFAULT_CONFIG);
  if (!isAdvisorArm(config)) return; // an arm without an advisor: nothing to do

  const events = new EventWriter(config.events_path);
  const adviceLog = env.LSO_ADVICE_LOG;
  const cwd = env.LSO_WORKSPACE_DIR || process.cwd();
  const hasTestCommand =
    env.LSO_GRADE_IN_PLACE === "1"
      ? false
      : Boolean(config.advisor.local_finish_gate) || existsSync(TEST_COMMAND);
  const session = new AdvisorSession({
    config,
    emit: (e) => events.emit(e),
    client: new AdvisorClient(config.advisor_model, { baseUrl: env.LSO_ADVISOR_BASE_URL, env }),
    readFile: (path) => readSmallFile(resolve(cwd, path)),
    log: adviceLog ? (r: AdviceRecord) => appendFileSync(adviceLog, `${JSON.stringify(r)}\n`) : undefined,
    hasTestCommand,
  });

  let started = false;
  let turns = 0;
  let baseSnapshot: Map<string, FileEntry> | null = null;

  pi.on("before_agent_start", async (event, ctx) => {
    const guidance = session.executorGuidance();
    const options = event.systemPromptOptions;
    if (guidance && !options.appendSystemPrompt.includes(guidance)) {
      options.appendSystemPrompt = [options.appendSystemPrompt, guidance].filter(Boolean).join("\n\n");
    }
    if (started) return;
    started = true;
    if (env.LSO_WORKSPACE_DIR || env.LSO_GRADE_IN_PLACE === "1" || existsSync(cwd)) {
      baseSnapshot = env.LSO_DISABLE_WORKSPACE_SCAN === "1" ? null : scanWorkspace(cwd);
    }
    session.renderPolicy(); // the guidance above and the tool description below, as the executor sees them
    session.setTask(taskText(event.prompt));
    const advice = await guarded("plan", () => session.atStart(ctx.signal));
    if (!advice) return;
    session.applied(advice);
    return { message: { customType: ADVICE_MESSAGE, content: advice.text, display: true } };
  });

  pi.on("turn_start", async () => {
    session.turnStart(turns++);
  });

  pi.on("tool_result", async (event) => {
    if (event.toolName === CONSULT_TOOL || event.parentToolCallId) return;
    let diskModified = false;
    if (event.toolName === "bash" && baseSnapshot) {
      diskModified = session.noteWorkspaceDiff(diffWorkspace(baseSnapshot, scanWorkspace(cwd)));
    }
    session.observe({ name: event.toolName, args: event.input, result: resultText(event), isError: event.isError }, diskModified);
  });

  pi.on("tool_call", async (event, ctx: ExtensionContext) => {
    if (event.toolName === CONSULT_TOOL || event.parentToolCallId) return;
    const stuck = session.stuckGate() ?? session.riskGate();
    if (stuck) return { block: true, reason: stuck };
    if (!session.isEdit(event.toolName, event.input as Record<string, unknown>)) return;
    const gate = session.reportGate();
    if (gate) return { block: true, reason: gate };
    const advice = await guarded("tool_call", () => session.beforeEdit(ctx.signal));
    if (!advice) return;
    session.applied(advice);
    return { block: true, reason: `${EDIT_HELD}\n\n${advice.text}` };
  });

  pi.on("turn_end", async (event, ctx: ExtensionContext) => {
    const message = event.message as {
      stopReason?: string;
      content?: unknown;
      usage?: { reasoningTokens?: number; completion_tokens_details?: { reasoning_tokens?: number } };
    };
    const stop = message.stopReason;
    if (ctx.signal?.aborted || stop === "aborted" || stop === "error") return;
    const content = Array.isArray(message.content) ? (message.content as { type?: string; text?: string; thinking?: string }[]) : [];
    const reasoningTokens =
      message.usage?.reasoningTokens ?? message.usage?.completion_tokens_details?.reasoning_tokens;
    session.note(
      content.map((c) => (c.type === "text" ? (c.text ?? "") : "")).join("\n"),
      content.map((c) => (c.type === "thinking" ? (c.thinking ?? "") : "")).join("\n"),
      typeof reasoningTokens === "number" ? reasoningTokens : undefined,
    );
    // A tool call written as text, a turn with no text at all, a length-truncated turn, or a
    // TensorFold loop_guard thinking-echo turn (`thinking === text`) is not the executor stopping:
    // the harness's nudge extension sends it back, so before_done/finish gates must not fire on it.
    const text = content.map((c) => (c.type === "text" ? (c.text ?? "") : "")).join("\n");
    const thinking = content.map((c) => (c.type === "thinking" ? (c.thinking ?? "") : "")).join("\n");
    const thinkingEcho = thinking.trim().length >= THINKING_ECHO_MIN_CHARS && text.trim() === thinking.trim();
    const stopping =
      stop !== "toolUse" &&
      stop !== "length" &&
      !content.some((c) => c.type === "toolCall") &&
      !event.toolResults?.length &&
      !TEXT_TOOL_CALL.test(text) &&
      !thinkingEcho &&
      text.trim() !== "";
    const closing =
      session.localFinishGate(stopping) ?? session.closingReport(stopping) ?? session.comeBack(stopping);
    if (closing) {
      return { entries: [{ type: "custom_message", customType: ADVICE_MESSAGE, content: closing, display: true }], continue: true };
    }
    const advice = await guarded("turn_end", () => session.atTurnEnd(ctx.signal, stopping));
    if (!advice) return;
    session.applied(advice);
    return {
      entries: [{ type: "custom_message", customType: ADVICE_MESSAGE, content: advice.text, display: true }],
      continue: true,
    };
  });

  if (session.consultEnabled) {
    pi.registerTool({
      name: CONSULT_TOOL,
      label: "Consult advisor",
      description: session.consultToolDescription(),
      parameters: Type.Object(consultParameters(session.consultFields)),
      executionMode: "sequential",
      async execute(_toolCallId, params, signal) {
        const result = await guarded("consult tool", () => session.consultTool(params, signal));
        if (result?.advice) session.applied(result.advice);
        const text = result?.text ?? "The advisor could not be reached. Continue on your own.";
        return { content: [{ type: "text", text }], details: { request_id: result?.advice?.requestId ?? null } };
      },
    });
  }
}

/** The consult tool's arguments, limited to the arm's `consult_fields` (`question` is required). */
export function consultParameters(fields: readonly string[]) {
  // The slot text describes the arguments; these are short labels only.
  const all = {
    question: Type.String({ description: "One specific question." }),
    tried: Type.Optional(Type.String({ description: "What you have done so far and what happened." })),
    hypothesis: Type.Optional(Type.String({ description: "What you think causes the bug." })),
    hypothesis_a: Type.Optional(Type.String({ description: "Primary root-cause hypothesis and planned change." })),
    hypothesis_b: Type.Optional(Type.String({ description: "Strongest alternative root-cause hypothesis." })),
    local_precedent: Type.Optional(
      Type.String({ description: "How sibling functions/tests in the repo handle this case, with counts." }),
    ),
  };
  // Typed as the full set: the arguments left out are optional, so the handler reads them as absent.
  return Object.fromEntries(
    Object.entries(all).filter(([k]) => k === "question" || fields.includes(k)),
  ) as typeof all;
}

/** The issue inside the adapter's prompt (`<issue>...</issue>`), or the whole prompt. */
export function taskText(prompt: string): string {
  const m = /<issue>\s*([\s\S]*?)\s*<\/issue>/.exec(prompt);
  return m ? m[1]! : prompt.trim();
}

function resultText(event: Pick<ToolResultEvent, "content">): string {
  return event.content.map((c) => (c.type === "text" ? c.text : "")).join("\n");
}

function readSmallFile(path: string): string | null {
  try {
    if (statSync(path).size > MAX_FILE_BYTES) return null;
    return readFileSync(path, "utf8");
  } catch {
    return null;
  }
}

/** The advisor must never take the agent down: a bug here is reported and the run goes on. */
async function guarded<T>(where: string, fn: () => Promise<T>): Promise<T | null> {
  try {
    return await fn();
  } catch (e) {
    process.stderr.write(`lso-advisor: ${where} failed: ${(e as Error).stack ?? e}\n`);
    return null;
  }
}
