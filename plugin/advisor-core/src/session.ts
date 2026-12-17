// One run's advisor: observations in, consults out. The binding feeds it its agent's events
// and injects the text it returns; everything sent to the advisor goes through here and is
// recorded as events (the exposure record) before it is sent.
import { limitCodeBlocks } from "./advice.js";
import {
  type Brief,
  type BriefContext,
  type BriefRequest,
  approxTokens,
  buildBrief,
  errorCategory,
} from "./brief.js";
import { type AdvisorClientLike, AdvisorClientError, type ChatMessage, type Completion } from "./client.js";
import type { AdvisorRunConfig } from "./config.js";
import type { Intervention, PromptSet } from "./contracts.js";
import type { EventInput } from "./events.js";
import {
  TEST_COMMAND,
  buildOrTestFailure,
  editLineDelta,
  editsFiles,
  errorText,
  isReproOrTestCommand,
  readsCode,
  testRun,
  type ToolObservation,
} from "./observe.js";
import { extractSkeleton, Redactor, RoleMap } from "./redact.js";
import { renderTemplate } from "./template.js";
import { type Decision, TriggerEngine } from "./triggers.js";

export const CONSULT_TOOL = "consult";
/** Appended to advice the provider cut at max_answer_tokens (finish_reason "length"), so the
 * executor knows it is incomplete. */
export const TRUNCATED_MARKER = "[advice truncated: the advisor hit its answer length limit]";
const RECENT = 12;
/** The executor's notes kept for the orient brief: its last few texts, each capped. */
const NOTES = 3;
const NOTE_CHARS = 600;
/** Edits kept for `{{edits}}`. */
const EDITS = 4;
/** The tool result of an edit refused by `report_gate`. */
export const REPORT_GATE =
  `This edit was not applied: before your first change, file your investigation report with the \`${CONSULT_TOOL}\` ` +
  "tool (what you reproduced, the symptoms, where you think the cause is and why). Then re-issue the edit if it still fits.";
/** Edits refused by `experiment_report` after the first report: before running anything. */
export const EXPERIMENT_RUN =
  "This edit was not applied: first run the experiment you chose from the advice (the tests, or a small program) " +
  `and compare what it shows with the advisor's prediction. Then report the result with the \`${CONSULT_TOOL}\` tool ` +
  "before you change code.";
/** ... and after running something, until the result is reported. */
export const EXPERIMENT_REPORT =
  `This edit was not applied: report what your experiment showed with the \`${CONSULT_TOOL}\` tool first. In ` +
  "`tried`: the experiment, its output, and the advisor's prediction for it; in `hypothesis`: the cause you now " +
  "think it is. Then re-issue the edit if it still fits.";
/** `experiment_report` refuses at most this many edits, so a consult the rules refuse cannot
 * block the executor for good. */
export const EXPERIMENT_GATE_MAX = 3;
/** The message that sends the executor back, by `closing_report`, when it stops after editing. */
export const CLOSING_REPORT =
  `Before you finish, file your closing report with the \`${CONSULT_TOOL}\` tool. In \`tried\`: what you changed and ` +
  "why, the latest test results, any existing test whose expectation contradicts the issue (and what you did about it), " +
  "and any advice you did not follow, and why. In `hypothesis`: why you think the fix is complete. Then act on the answer.";
/** `come_back_turns`: asks the executor to report when it may be stuck. */
export const comeBack = (turns: number): string =>
  `You have gone ${turns} turns without a report to the advisor. If a prediction failed, tests still fail, or ` +
  "you are stuck on a sub-problem (a build error, a helper that will not work), report it now with the " +
  `\`${CONSULT_TOOL}\` tool: in \`tried\`, what you did and the output; in \`question\`, what blocks you. If you ` +
  "are making clear progress, continue.";
/** ... and sends back an executor that stops without ever having reported. */
export const STOP_UNREPORTED =
  `You are stopping without having reported to the advisor. File your investigation report with the \`${CONSULT_TOOL}\` ` +
  "tool now (what you reproduced, the symptoms, where you think the cause is and why), then fix the issue.";
/** `come_back_turns` asks at most this many times in a run. */
export const COME_BACK_MAX = 2;
/** `stuck_report`: from this turn, STUCK_FAILURES failed calls among the last STUCK_WINDOW
 * since the executor's last report count as stuck. Set from the logged dev runs (docs/lab-notes.md,
 * 2026-10-09): runs where this fires resolve about half as often as the rest. */
export const STUCK_FROM_TURN = 30;
export const STUCK_WINDOW = 10;
export const STUCK_FAILURES = 4;
/** ... it fires at most this many times in a run, and refuses at most STUCK_GATE_MAX calls
 * each time, so a consult the rules refuse cannot block the executor for good. */
export const STUCK_MAX = 2;
export const STUCK_GATE_MAX = 3;
/** The tool result of a call refused by `stuck_report`. */
export const stuckGate = (failed: number, latest: string): string =>
  `This call was not run: ${failed} of your last ${STUCK_WINDOW} tool calls failed (the latest: ${latest}). ` +
  `Report to the advisor with the \`${CONSULT_TOOL}\` tool before you go on: in \`tried\`, what you are trying to do ` +
  "and the failing command with its output; in `question`, what blocks you. Then continue.";
/** `risk_gate` (H-check): fires at most RISK_MAX times per run, refusing up to RISK_GATE_MAX
 * calls per firing until the executor files a two-hypothesis `consult`. */
export const RISK_MAX = 2;
export const RISK_GATE_MAX = 3;
export const FINISH_GATE_MAX = 2;
export const riskGateMessage = (reason: string): string =>
  `This call was not run: risk escalation triggered (${reason}). ` +
  `Call the \`${CONSULT_TOOL}\` tool with two competing hypotheses (\`hypothesis_a\`, \`hypothesis_b\`), ` +
  "`local_precedent`, and a sharp `question` before continuing.";
export const localFinishGateMessage = (issues: string[], canConsult: boolean, testCommand = TEST_COMMAND): string =>
  `Finish check blocked — resolve these local verification gaps before stopping:\n${issues.map((i) => `- ${i}`).join("\n")}\n` +
  (canConsult
    ? `Fix and re-run \`${testCommand}\` locally (or call \`${CONSULT_TOOL}\` if you are unsure why it fails).`
    : `Fix and re-run \`${testCommand}\` locally before finishing.`);
// Results of calls the session's own gates refused: not failures of the executor's work.
const REFUSED = /^This (edit was not applied|call was not run)/;

/** `clarify`: the most lines of a file, or of test output, sent in a follow-up. */
export const CLARIFY_MAX_LINES = 40;

/** The consult tool's arguments, as the executor wrote them. */
export interface ConsultArgs {
  question: string;
  tried?: string;
  hypothesis?: string;
  hypothesis_a?: string;
  hypothesis_b?: string;
  local_precedent?: string;
}

/** Advice ready to inject, and the request it answers (for `applied`). */
export interface Advice {
  requestId: string;
  text: string;
  /** Code lines cut by max_advice_code_lines. */
  codeLinesRemoved: number;
}

/** One consult in full, for the plugin's own log next to events.jsonl: the exact messages
 * sent and the advice as received and as injected. */
export interface AdviceRecord {
  request_id: string;
  intervention: Intervention;
  turn: number;
  level: string;
  prompt_hash: string;
  system: string;
  brief: string;
  /** Earlier exchanges re-sent with the brief (`memory`). */
  history_turns: number;
  /** `clarify`: what the advisor asked for and what was sent back. */
  followup: { requested: string; sent: string } | null;
  advice: string | null;
  injected: string | null;
  error: string | null;
  /** Placeholder to real identifier, the whole session's map as of this consult. */
  role_map: Record<string, string>;
}

/** What the advisor may ask for with `clarify`: a file range, a structural skeleton (L1.5),
 * or the latest test output. */
export type ClarifyRequest =
  | { kind: "file"; path: string; start: number; end: number }
  | { kind: "skeleton"; path: string }
  | { kind: "test_output" };

/** The advisor's reply read as a `clarify` request: exactly one line, `FILE <path>:<start>-<end>`,
 * `SKELETON <path>`, or `TEST_OUTPUT` (backticks around it allowed). Anything else is an answer. */
export function parseClarify(reply: string): ClarifyRequest | null {
  const line = reply.trim().replace(/^`+|`+$/g, "").trim();
  if (line.includes("\n")) return null;
  if (/^TEST_OUTPUT$/.test(line)) return { kind: "test_output" };
  const sk = /^SKELETON\s+(\S+)$/.exec(line);
  if (sk) return { kind: "skeleton", path: sk[1]! };
  const m = /^FILE\s+(\S+):(\d+)\s*-\s*(\d+)$/.exec(line);
  return m ? { kind: "file", path: m[1]!, start: Number(m[2]), end: Number(m[3]) } : null;
}

export interface WorkspaceDiff {
  files: string[];
  addedLines: number;
  removedLines: number;
}

export interface AdvisorSessionOptions {
  config: AdvisorRunConfig;
  emit: (event: EventInput) => void;
  client: AdvisorClientLike;
  readFile?: (path: string) => string | null;
  log?: (record: AdviceRecord) => void;
  /** Milliseconds, for advisor_error latency when the client reports none. */
  now?: () => number;
  /** Command recognized as the project's test suite (default `/opt/lso/run-tests`). */
  testCommand?: string;
  /** Whether `testCommand` exists in this workspace (false for in-place / non-git tasks). */
  hasTestCommand?: boolean;
}

export class AdvisorSession {
  readonly engine: TriggerEngine;
  readonly roles: RoleMap;
  readonly prompts: PromptSet;
  private task = "";
  private recent: ToolObservation[] = [];
  private lastFailure: ToolObservation | null = null;
  private lastTestRun: ToolObservation | null = null;
  private failedTests: string[] = [];
  private lastEdit: BriefContext["lastEdit"] = null;
  private notes: string[] = [];
  private thinking = "";
  private edits: { path: string; text: string }[] = [];
  /** Earlier briefs and the advisor's answers to them, for `memory`. */
  private history: { brief: string; answer: string }[] = [];
  private requests = 0;
  /** Consult tool calls that reached the advisor: the executor's reports. */
  private reports = 0;
  /** A file edit since the last report (`closing_report`). */
  private editedSinceReport = false;
  private closingAsked = false;
  /** A command run since the last report, not a read or an edit (`experiment_report`). */
  private ranSinceReport = false;
  private experimentBlocks = 0;
  /** Turns since the last report, or since the start (`come_back_turns`). */
  private turnsSinceReport = 0;
  private comeBacks = 0;
  private stopUnreportedAsked = false;
  /** `stuck_report`: whether each tool call since the last report failed, and the latest failure. */
  private failures: boolean[] = [];
  private latestFailure = "";
  private stuckFires = 0;
  /** Calls left to refuse for the current firing; 0 when it is not armed. */
  private stuckBlocks = 0;
  // H-check v2: unforgeable telemetry, risk-gated escalation, and hard local finish gate.
  private seenReproRed = false;
  private reproRedToGreen = false;
  private postEditTestState: string = "NO_EDITS";
  private postEditTestFails = 0;
  private editedFiles = new Set<string>();
  private totalAddedLines = 0;
  private totalRemovedLines = 0;
  private diskEditedFiles = new Set<string>();
  private diskAddedLines = 0;
  private diskRemovedLines = 0;
  private frictionOutcomes: boolean[] = [];
  private riskFires = 0;
  private riskBlocks = 0;
  private riskReason = "";
  private finishBlocks = 0;
  private policyDone = false;

  readonly testCommand: string;
  readonly hasTestCommand: boolean;

  constructor(private readonly opts: AdvisorSessionOptions) {
    const { advisor, run } = opts.config;
    this.testCommand = opts.testCommand ?? TEST_COMMAND;
    this.hasTestCommand = opts.hasTestCommand ?? true;
    this.engine = new TriggerEngine(advisor, this.testCommand);
    this.prompts = opts.config.prompts;
    this.roles = new RoleMap({
      surrogates: advisor.surrogates && advisor.level !== "L3",
      seed: `${run.experiment}/${run.arm}/${run.task}/${run.seed}`,
    });
    if (advisor.level !== "L3") this.roles.seedProject(run.task);
  }

  private get settings() {
    return this.opts.config.advisor;
  }

  /** The arguments the consult tool offers; configs from before the setting offer all of them. */
  get consultFields(): readonly string[] {
    return this.settings.consult_fields ?? ["question", "tried", "hypothesis", "hypothesis_a", "hypothesis_b", "local_precedent"];
  }

  get consultEnabled(): boolean {
    return this.settings.interventions.includes("consult");
  }

  // Each slot gets exactly its placeholders from docs/spec.md (Research design); the harness
  // rejects any other name when it loads a prompt set. `brief` is rendered by buildBrief.

  executorGuidance(): string {
    const { max_consults, field_target_words } = this.settings;
    return renderTemplate(this.prompts.texts.executor_guidance, { max_consults, field_target_words }).trim();
  }

  consultToolDescription(): string {
    const { max_consults, field_target_words } = this.settings;
    return renderTemplate(this.prompts.texts.consult_tool, { max_consults, field_target_words }).trim();
  }

  advisorSystem(): string {
    const { level, max_answer_tokens, answer_target_words, clarify } = this.settings;
    return renderTemplate(this.prompts.texts.advisor_system, {
      level,
      max_answer_tokens: max_answer_tokens ?? "unlimited",
      // null: no target, and a "...: {{answer_target_words}}" line is dropped.
      answer_target_words,
      // The {{#clarify}} section: kept only when the arm allows a follow-up.
      clarify: clarify ? "yes" : "",
    }).trim();
  }

  /** policy_rendered, once, before anything else the session emits: the help-policy text the
   * executor sees. The guidance is what the binding appends to the system prompt; the tool
   * description is null when the consult tool is not registered. The binding calls it at session
   * start, and every entry point below calls it too, so it always comes first. */
  renderPolicy(): void {
    if (this.policyDone) return;
    this.policyDone = true;
    this.opts.emit({
      type: "policy_rendered",
      prompt_hash: this.prompts.hash,
      executor_guidance: this.executorGuidance(),
      consult_tool: this.consultEnabled ? this.consultToolDescription() : null,
    });
  }

  /** The task text the briefs summarize (the issue, from the executor's first prompt). */
  setTask(text: string): void {
    this.task = text;
    this.roles.noteText(text);
  }

  turnStart(turn: number): void {
    this.engine.turnStart(turn);
    this.turnsSinceReport++;
    if (
      this.settings.risk_gate &&
      this.settings.no_edit_stall_turns > 0 &&
      !this.engine.hasEdited &&
      turn >= this.settings.no_edit_stall_turns
    ) {
      this.armRisk(`search stall: ${turn} turns without an edit`);
    }
  }

  /** The executor's own text in a turn (not its tool calls): its findings, for `orient`,
   * plus reasoning length for `risk_gate`. */
  note(text: string, thinking = "", reasoningTokens?: number): void {
    if (thinking.trim()) {
      this.thinking = thinking.trim();
      this.roles.noteText(this.thinking);
    }
    const t = text.trim();
    this.roles.noteText(t);
    if (t) this.notes = [...this.notes, t.length > NOTE_CHARS ? `${t.slice(0, NOTE_CHARS)}…` : t].slice(-NOTES);
    if (this.settings.risk_gate && this.settings.reasoning_stall_tokens > 0) {
      const tokens = reasoningTokens ?? (thinking.trim() ? approxTokens(thinking) : 0);
      if (tokens > this.settings.reasoning_stall_tokens) {
        this.armRisk(`reasoning stall: ${tokens} reasoning tokens in one turn`);
      }
    }
  }

  /** Syncs actual on-disk workspace modifications (e.g. files written via `bash` redirects or
   * scripts) into telemetry and edit-tracking before or right after `observe`. Returns true if
   * new disk modifications appeared since the previous sync. */
  noteWorkspaceDiff(diff: WorkspaceDiff): boolean {
    let newlyModified = false;
    for (const f of diff.files) {
      if (!this.diskEditedFiles.has(f) && !this.editedFiles.has(f)) newlyModified = true;
      this.diskEditedFiles.add(f);
    }
    if (
      diff.files.length > 0 &&
      (diff.addedLines !== this.diskAddedLines || diff.removedLines !== this.diskRemovedLines)
    ) {
      newlyModified = true;
    }
    this.diskAddedLines = diff.addedLines;
    this.diskRemovedLines = diff.removedLines;
    if (newlyModified) {
      this.engine.markExternalEdit();
      this.editedSinceReport = true;
      this.postEditTestState = "NOT_RUN";
      this.reproRedToGreen = false;
    }
    return newlyModified;
  }

  observe(obs: ToolObservation, diskModifiedInCall = false): void {
    this.engine.observe(obs);
    this.roles.noteText(`${JSON.stringify(obs.args)}\n${obs.result}`);
    this.recent = [...this.recent, obs].slice(-RECENT);
    const run = testRun(obs, this.testCommand);
    if (buildOrTestFailure(obs, this.testCommand)) this.lastFailure = obs;
    if (obs.name === "bash" && !readsCode(obs, this.testCommand) && !editsFiles(obs) && !diskModifiedInCall) {
      this.ranSinceReport = true;
    }
    if (!REFUSED.test(obs.result)) {
      this.noteOutcome(obs);
      this.noteFriction(obs, run);
    }
    if (run) {
      this.failedTests = run.failedTests;
      this.lastTestRun = obs;
      if (this.engine.hasEdited) {
        this.postEditTestState = run.buildFailed
          ? "BUILD_FAILED"
          : run.failed
            ? `TESTS_FAILED (${run.failedTests.length || "?"} failing)`
            : "PASS";
        this.postEditTestFails = run.failed ? this.postEditTestFails + 1 : 0;
      }
    }
    const isShellVerify = !REFUSED.test(obs.result) && !diskModifiedInCall && isReproOrTestCommand(obs, this.testCommand);
    if (isShellVerify) {
      const failed = obs.isError || Boolean(run?.failed);
      if (failed) {
        this.seenReproRed = true;
      } else if (this.seenReproRed && this.engine.hasEdited) {
        this.reproRedToGreen = true;
      }
      if (!this.hasTestCommand && !run && this.engine.hasEdited) {
        this.postEditTestState = failed
          ? "LOCAL_CMD_FAILED (no harness test script)"
          : "LOCAL_CMD_OK (verified via shell; no harness test script)";
        this.postEditTestFails = failed ? this.postEditTestFails + 1 : 0;
      }
    }
    const delta = editLineDelta(obs);
    if (delta) {
      this.editedFiles.add(delta.path);
      this.totalAddedLines += delta.added;
      this.totalRemovedLines += delta.removed;
      this.postEditTestState = "NOT_RUN";
      this.reproRedToGreen = false;
    } else if (editsFiles(obs)) {
      this.postEditTestState = "NOT_RUN";
      this.reproRedToGreen = false;
    }
    const path = typeof obs.args.path === "string" ? obs.args.path : null;
    if (path && !obs.isError && (obs.name === "edit" || obs.name === "write")) {
      const edits = obs.args.edits as { newText?: string }[] | undefined;
      const text = obs.name === "write" ? String(obs.args.content ?? "") : (edits ?? []).map((e) => e.newText ?? "").join("\n");
      this.lastEdit = { path, text };
      this.edits = [...this.edits, { path, text }].slice(-EDITS);
      this.editedSinceReport = true;
    }
  }

  /** Harness-computed zero-code telemetry block for `{{telemetry}}`. */
  formatTelemetry(): string {
    const used = this.engine.consultsUsed;
    const max = this.settings.max_consults;
    const left = this.engine.consultsLeft;
    const win = this.settings.friction_window || 8;
    const recentFails = this.frictionOutcomes.filter(Boolean).length;
    const allEdited = new Set([...this.editedFiles, ...this.diskEditedFiles]);
    const added = Math.max(this.totalAddedLines, this.diskAddedLines);
    const removed = Math.max(this.totalRemovedLines, this.diskRemovedLines);
    const reproLine = this.hasTestCommand
      ? `- Repro Red->Green: ${this.reproRedToGreen ? "YES" : "NO"}`
      : `- Local shell verification: ${
          this.reproRedToGreen
            ? "RED_TO_GREEN"
            : this.postEditTestState.startsWith("LOCAL_CMD_OK")
              ? "LAST_CMD_OK (no standalone harness test suite in container)"
              : this.seenReproRed
                ? "FAILING_CMD_SEEN (no standalone harness test suite in container)"
                : "NO_STANDALONE_TEST_SUITE (verify via local commands)"
        }`;
    const postEditState =
      !this.hasTestCommand && this.postEditTestState === "NOT_RUN"
        ? "NOT_RUN_SINCE_LAST_EDIT (no standalone harness test suite in container)"
        : !this.hasTestCommand && this.postEditTestState === "NO_EDITS"
          ? "NO_WORKSPACE_EDITS_YET (no standalone harness test suite in container)"
          : this.postEditTestState;
    return [
      `- Turn / budget: turn ${this.engine.turn}, ${used}/${max} consults used (${left} left)`,
      reproLine,
      `- Latest post-edit check: ${postEditState}`,
      `- Diff footprint: ${allEdited.size} file(s) edited (+${added} / -${removed} lines)`,
      `- Recent friction: ${recentFails}/${Math.min(this.frictionOutcomes.length, win)} recent tool calls failed; consecutive post-edit test failures: ${this.postEditTestFails}`,
    ].join("\n");
  }

  private context(intervention: Intervention): BriefContext {
    // Before stopping, a test run that passed after the last edit makes older failures stale.
    const stale = intervention === "before_done" && this.engine.testSinceEdit?.failed === false;
    return {
      task: this.task,
      recent: this.recent,
      lastFailure: stale ? null : this.lastFailure,
      failedTests: stale ? [] : this.failedTests,
      lastEdit: this.lastEdit,
      notes: this.notes,
      thinking: this.thinking,
      edits: this.edits,
      telemetry: this.formatTelemetry(),
    };
  }

  /** trigger_skipped for every harness trigger the engine passed over since the last call. */
  private emitSkips(): void {
    for (const s of this.engine.takeSkips()) {
      this.opts.emit({ type: "trigger_skipped", intervention: s.intervention, reason: s.reason, turn: s.turn });
    }
  }

  /** Before the first model call: the plan review, if configured. */
  async atStart(signal?: AbortSignal): Promise<Advice | null> {
    this.renderPolicy();
    const decision = this.engine.start();
    this.emitSkips();
    return this.onDecision(decision, {}, signal);
  }

  /** At the end of a turn: a harness trigger, if one is due. `stopping`: the turn made no tool
   * calls (the executor is about to finish), which is when before_done fires. */
  async atTurnEnd(signal?: AbortSignal, stopping = false): Promise<Advice | null> {
    this.renderPolicy();
    const decision = this.engine.turnEnd(stopping);
    this.emitSkips();
    const words = decision?.kind === "fire" && decision.fire.intervention === "before_done" ? { question: this.beforeDoneQuestion() } : {};
    return this.onDecision(decision, words, signal);
  }

  /** The executor is about to make its first edit: orient, if it has not fired yet. */
  async beforeEdit(signal?: AbortSignal): Promise<Advice | null> {
    this.renderPolicy();
    const decision = this.engine.beforeEdit();
    this.emitSkips();
    return this.onDecision(decision, {}, signal);
  }

  /** The reason to refuse an edit, or null when it may go ahead. `report_gate`: while the
   * executor has filed no report and a consult is left for one. `experiment_report`: after the
   * first report, until the executor has run an experiment and reported its result (while a
   * consult is left beyond the closing report's), at most EXPERIMENT_GATE_MAX times. */
  reportGate(): string | null {
    const left = this.engine.consultsLeft - this.engine.reserved;
    if (this.settings.report_gate && this.reports === 0 && left > 0) return REPORT_GATE;
    const spare = left - (this.settings.closing_report ? 1 : 0);
    if (!this.settings.experiment_report || this.reports !== 1 || spare <= 0) return null;
    if (this.experimentBlocks >= EXPERIMENT_GATE_MAX) return null;
    this.experimentBlocks++;
    return this.ranSinceReport ? EXPERIMENT_REPORT : EXPERIMENT_RUN;
  }

  /** `closing_report`: the message that sends the executor back to file a closing report,
   * once, when it stops with edits it has not reported and a consult left; null otherwise. */
  closingReport(stopping: boolean): string | null {
    if (!this.settings.closing_report || !stopping || this.closingAsked) return null;
    if (!this.editedSinceReport || this.engine.consultsLeft <= 0) return null;
    this.closingAsked = true;
    return CLOSING_REPORT;
  }

  /** `come_back_turns`: the message that sends the executor back to report, or null. When it
   * stops without ever having reported, once (while a consult is left); otherwise after that
   * many turns without a report since its first one, at most COME_BACK_MAX times (while a
   * consult is left beyond the closing report's). */
  comeBack(stopping: boolean): string | null {
    const turns = this.settings.come_back_turns;
    if (!turns) return null;
    const left = this.engine.consultsLeft - this.engine.reserved;
    if (stopping) {
      if (this.reports > 0 || this.stopUnreportedAsked || left <= 0) return null;
      this.stopUnreportedAsked = true;
      return STOP_UNREPORTED;
    }
    const spare = left - (this.settings.closing_report ? 1 : 0);
    if (this.reports === 0 || this.turnsSinceReport < turns || spare <= 0 || this.comeBacks >= COME_BACK_MAX) return null;
    this.comeBacks++;
    this.turnsSinceReport = 0;
    return comeBack(turns);
  }

  private noteOutcome(obs: ToolObservation): void {
    if (!this.settings.stuck_report) return;
    this.failures = [...this.failures, obs.isError].slice(-STUCK_WINDOW);
    if (obs.isError) {
      const line = errorText(obs.result, 1).trim();
      this.latestFailure = `\`${obs.name}\`: ${line.length > 160 ? `${line.slice(0, 160)}…` : line}`;
    }
    const failed = this.failures.filter(Boolean).length;
    const spare = this.engine.consultsLeft - this.engine.reserved - (this.settings.closing_report ? 1 : 0);
    if (this.stuckBlocks || this.engine.turn < STUCK_FROM_TURN || failed < STUCK_FAILURES) return;
    if (this.stuckFires >= STUCK_MAX || spare <= 0) return;
    this.stuckFires++;
    this.stuckBlocks = STUCK_GATE_MAX;
  }

  /** `stuck_report`: the reason to refuse any tool call but the consult tool, or null. Armed when
   * STUCK_FAILURES of the last STUCK_WINDOW calls since the last report failed (from turn
   * STUCK_FROM_TURN, at most STUCK_MAX times); it refuses at most STUCK_GATE_MAX calls, and a
   * report disarms it. */
  stuckGate(): string | null {
    if (!this.stuckBlocks) return null;
    this.stuckBlocks--;
    return stuckGate(this.failures.filter(Boolean).length, this.latestFailure);
  }

  private armRisk(reason: string): void {
    const spare = this.engine.consultsLeft - this.engine.reserved;
    if (this.riskBlocks || this.riskFires >= RISK_MAX || spare <= 0) return;
    this.riskFires++;
    this.riskBlocks = RISK_GATE_MAX;
    this.riskReason = reason;
  }

  private noteFriction(obs: ToolObservation, run: ReturnType<typeof testRun>): void {
    const win = this.settings.friction_window || 8;
    const failed = obs.isError || Boolean(run?.failed);
    this.frictionOutcomes = [...this.frictionOutcomes, failed].slice(-win);
    if (!this.settings.risk_gate) return;
    const recentFails = this.frictionOutcomes.filter(Boolean).length;
    if (this.settings.friction_failures > 0 && recentFails >= this.settings.friction_failures) {
      this.armRisk(`execution friction: ${recentFails} of the last ${win} tool calls failed`);
    }
    if (
      run?.failed &&
      this.engine.hasEdited &&
      this.settings.post_edit_test_failures > 0 &&
      this.postEditTestFails + 1 >= this.settings.post_edit_test_failures
    ) {
      this.armRisk(`repeated test failures: ${this.postEditTestFails + 1} consecutive failed post-edit test runs`);
    }
  }

  /** `risk_gate`: refuses non-consult tool calls when a stall or friction trigger armed it. */
  riskGate(): string | null {
    if (!this.riskBlocks) return null;
    this.riskBlocks--;
    return riskGateMessage(this.riskReason);
  }

  /** `local_finish_gate`: replaces prose `closing_report`. Allows immediate $0 finish when
   * post-edit tests pass cleanly and a repro transitioned Red->Green; otherwise blocks stop. */
  localFinishGate(stopping: boolean): string | null {
    if (!this.settings.local_finish_gate || !stopping) return null;
    if (this.finishBlocks >= FINISH_GATE_MAX) return null;
    const issues: string[] = [];
    if (!this.engine.hasEdited) {
      issues.push("No files have been edited yet.");
    } else {
      if (this.postEditTestState === "NOT_RUN") {
        issues.push(`\`${this.testCommand}\` has not been run since your last edit.`);
      } else if (this.postEditTestState === "BUILD_FAILED") {
        issues.push(`The latest \`${this.testCommand}\` failed to build or collect tests.`);
      } else if (this.postEditTestState.startsWith("TESTS_FAILED")) {
        issues.push(`The latest \`${this.testCommand}\` still has failing tests (${this.postEditTestState}).`);
      }
      if (!this.reproRedToGreen) {
        issues.push("No failing reproduction or test transitioned Red -> Green after your latest edit.");
      }
    }
    if (!issues.length) return null;
    this.finishBlocks++;
    return localFinishGateMessage(issues, this.consultEnabled && this.engine.consultsLeft > 0, this.testCommand);
  }

  /** Is this call one that changes files (so `beforeEdit` applies)? */
  isEdit(name: string, args: Record<string, unknown>): boolean {
    return editsFiles({ name, args, result: "", isError: false });
  }

  /** before_done's question. It is skipped when the tests passed after the last edit, so the
   * tests either failed then or were not run. */
  private beforeDoneQuestion(): string {
    const tests = this.engine.testSinceEdit?.failed
      ? "The last test run after my change failed (output above)."
      : "I have not run the tests since my last change.";
    return `I think I am done. ${tests} Sanity-check my approach given that: is the fix in the right place, and what might I have missed?`;
  }

  /** The consult tool. Returns the text for the tool result: the advice, or why there is none.
   * A request the consult rules or the budget turn down is `consult_refused` (with
   * `budget_exhausted` the first time the budget does) and uses up nothing. */
  async consultTool(args: ConsultArgs, signal?: AbortSignal): Promise<{ text: string; advice: Advice | null }> {
    this.renderPolicy();
    this.roles.noteText(
      [args.question, args.tried, args.hypothesis, args.hypothesis_a, args.hypothesis_b, args.local_precedent]
        .filter(Boolean)
        .join("\n"),
    );
    const decision = this.engine.requestConsult(args);
    if (decision.kind === "refused") {
      this.opts.emit({ type: "consult_refused", reason: decision.rule, turn: this.engine.turn });
      return { text: decision.message, advice: null };
    }
    if (decision.kind === "exhausted") {
      this.opts.emit({ type: "consult_refused", reason: "max_consults", turn: this.engine.turn });
      await this.onDecision(decision, {}, signal);
      return { text: `No advisor consults left (${decision.limit} used). Continue on your own.`, advice: null };
    }
    this.opts.emit({ type: "consult_requested", reason: args.question ?? "", turn: this.engine.turn });
    this.reports++;
    this.editedSinceReport = false;
    this.ranSinceReport = false;
    this.turnsSinceReport = 0;
    this.failures = [];
    this.stuckBlocks = 0;
    this.frictionOutcomes = [];
    this.postEditTestFails = 0;
    this.riskBlocks = 0;
    this.riskReason = "";
    const advice = await this.onDecision(
      decision,
      {
        question: args.question,
        tried: args.tried,
        hypothesis: args.hypothesis,
        hypothesis_a: args.hypothesis_a,
        hypothesis_b: args.hypothesis_b,
        local_precedent: args.local_precedent,
      },
      signal,
    );
    if (advice) return { text: advice.text, advice };
    return { text: "The advisor could not be reached. Continue on your own.", advice: null };
  }

  /** The binding injected the advice. */
  applied(advice: Advice): void {
    this.opts.emit({
      type: "advice_applied",
      request_id: advice.requestId,
      turn: this.engine.turn,
      injected_text: advice.text,
      code_lines_removed: advice.codeLinesRemoved,
    });
  }

  private async onDecision(
    decision: Decision | null,
    words: Pick<BriefRequest, "question" | "tried" | "hypothesis" | "hypothesis_a" | "hypothesis_b" | "local_precedent">,
    signal?: AbortSignal,
  ): Promise<Advice | null> {
    if (!decision) return null;
    if (decision.kind === "exhausted") {
      if (decision.report) this.opts.emit({ type: "budget_exhausted", consults_used: decision.used, limit: decision.limit });
      return null;
    }
    const { fire } = decision;
    if (fire.intervention !== "consult") {
      this.opts.emit({ type: "trigger_fired", intervention: fire.intervention, reason: fire.reason, turn: fire.turn });
    }
    const brief = this.brief({ ...fire, ...words });
    return this.consult(fire.intervention, brief, signal);
  }

  brief(req: BriefRequest): Brief {
    const brief = buildBrief(
      this.settings.level,
      this.prompts.texts.brief,
      req,
      this.context(req.intervention),
      this.roles,
      this.opts.readFile,
      this.settings.max_brief_tokens,
    );
    this.opts.emit({
      type: "brief_built",
      level: this.settings.level,
      tokens: brief.tokens,
      identifiers_redacted: brief.identifiersRedacted,
      role_map_size: this.roles.size,
      truncated: brief.truncated,
      role_map: this.roles.mapFor(brief.text),
    });
    return brief;
  }

  /** `clarify`: the item the advisor asked for, fetched and redacted at the arm's level. */
  followupText(ask: ClarifyRequest): string {
    const level = this.settings.level;
    const verbatim = level === "L3";
    const r = new Redactor(this.roles);
    let body: string;
    if (ask.kind === "file") {
      body = this.fileExcerpt(ask, r);
    } else if (ask.kind === "skeleton") {
      body = this.fileSkeleton(ask, r);
    } else {
      const run = this.lastTestRun;
      if (!run) body = "The tests have not been run yet.";
      else if (level === "L0") body = testRun(run)?.failed ? errorCategory(run, this.failedTests.length) : "The tests pass.";
      else if (level === "L1") body = r.prose(errorText(run.result, 8));
      else {
        const tail = run.result.split("\n").map((l) => l.trimEnd()).filter(Boolean).slice(-CLARIFY_MAX_LINES).join("\n");
        body = verbatim ? tail : r.prose(tail);
      }
    }
    const what =
      ask.kind === "file"
        ? "the file excerpt"
        : ask.kind === "skeleton"
          ? "the structural skeleton"
          : "the latest test output";
    const text = `Here is ${what} you asked for:\n\n${body}\n\nNow answer the question in the brief.`;
    return verbatim ? text : this.roles.sweep(text).text;
  }

  private fileSkeleton(ask: Extract<ClarifyRequest, { kind: "skeleton" }>, r: Redactor): string {
    const level = this.settings.level;
    const verbatim = level === "L3";
    const path = verbatim ? ask.path : this.roles.restore(ask.path);
    const unavailable = "That file is not available.";
    if (path.startsWith("/") || path.split("/").includes("..")) return unavailable;
    const content = this.opts.readFile?.(path) ?? null;
    if (content === null) return unavailable;
    const skel = extractSkeleton(content, r, CLARIFY_MAX_LINES);
    const body = skel || "[no declarations or control-flow headers found]";
    return `${verbatim ? path : r.file(path)} (skeleton)\n${body}`;
  }

  private fileExcerpt(ask: Extract<ClarifyRequest, { kind: "file" }>, r: Redactor): string {
    const level = this.settings.level;
    if (level === "L0" || level === "L1") return `Code is not shared at this level (${level}).`;
    const path = level === "L3" ? ask.path : this.roles.restore(ask.path);
    const unavailable = "That file is not available.";
    if (path.startsWith("/") || path.split("/").includes("..")) return unavailable;
    const content = this.opts.readFile?.(path) ?? null;
    if (content === null) return unavailable;
    const lines = content.split("\n");
    const from = Math.max(1, Math.min(ask.start, ask.end));
    const to = Math.min(lines.length, Math.max(ask.start, ask.end), from + CLARIFY_MAX_LINES - 1);
    if (from > to) return `${unavailable} It has ${lines.length} lines.`;
    const width = String(to).length;
    const verbatim = level === "L3";
    const numbered = lines
      .slice(from - 1, to)
      .map((l, i) => `${String(from + i).padStart(width)} | ${verbatim ? l : r.code(l)}`)
      .join("\n");
    return `${verbatim ? path : r.file(path)}:${from}-${to}\n${numbered}`;
  }

  private async consult(intervention: Intervention, brief: Brief, signal?: AbortSignal): Promise<Advice | null> {
    const requestId = `r${++this.requests}`;
    const system = this.advisorSystem();
    const history: ChatMessage[] = this.settings.memory
      ? this.history.flatMap((h): ChatMessage[] => [
          { role: "user", content: h.brief },
          { role: "assistant", content: h.answer },
        ])
      : [];
    const historyTurns = history.length / 2;
    const record: AdviceRecord = {
      request_id: requestId,
      intervention,
      turn: this.engine.turn,
      level: this.settings.level,
      prompt_hash: this.prompts.hash,
      system,
      brief: brief.text,
      history_turns: historyTurns,
      followup: null,
      advice: null,
      injected: null,
      error: null,
      role_map: this.roles.toObject(),
    };
    const now = this.opts.now ?? (() => performance.now());
    const start = now();
    // Recorded before it is sent: what left the machine is in events.jsonl even if the run dies.
    this.opts.emit({
      type: "advisor_request",
      request_id: requestId,
      // An estimate (4 characters a token); advisor_response.prompt_tokens is the provider's count.
      input_tokens: approxTokens(system) + brief.tokens + history.reduce((n, m) => n + approxTokens(m.content), 0),
      brief_text: brief.text,
      prompt_hash: this.prompts.hash,
      history_turns: historyTurns,
    });
    const call = async (continuation: ChatMessage[]): Promise<Completion> => {
      const done = await this.opts.client.complete({
        system,
        user: brief.text,
        history,
        continuation,
        maxTokens: this.settings.max_answer_tokens,
        requestId,
        signal,
      });
      this.opts.emit({
        type: "advisor_response",
        request_id: requestId,
        output_tokens: done.outputTokens,
        cached_tokens: done.cachedTokens,
        latency_ms: done.latencyMs,
        prompt_tokens: done.promptTokens,
        reasoning_tokens: done.reasoningTokens,
        finish_reason: done.finishReason,
        advice_text: done.text,
      });
      return done;
    };
    try {
      let done = await call([]);
      // clarify: one follow-up at most, so a second request is taken as the answer.
      const ask = this.settings.clarify ? parseClarify(done.text) : null;
      if (ask) {
        const requested = done.text.trim();
        const sent = this.followupText(ask);
        this.opts.emit({ type: "advisor_followup", request_id: requestId, requested, sent_text: sent, tokens: approxTokens(sent) });
        record.followup = { requested, sent };
        record.role_map = this.roles.toObject();
        done = await call([
          { role: "assistant", content: done.text },
          { role: "user", content: sent },
        ]);
      }
      // Nothing to inject, and an empty assistant turn in the history fails every later consult
      // (HTTP 400): a failed consult, kept out of the history.
      if (!done.text.trim()) {
        throw new Error(`empty answer (finish_reason ${done.finishReason}, ${done.reasoningTokens ?? "?"} reasoning tokens)`);
      }
      this.history.push({ brief: brief.text, answer: done.text });
      const restored = this.roles.restore(done.text.trim());
      const code = limitCodeBlocks(restored, this.settings.rules.max_advice_code_lines);
      const advice = done.finishReason === "length" ? `${code.text}\n${TRUNCATED_MARKER}` : code.text;
      const text = renderTemplate(this.prompts.texts.advice_injection, {
        advice,
        consults_left: this.engine.consultsLeft,
      }).trim();
      this.log({ ...record, advice: done.text, injected: text });
      return { requestId, text, codeLinesRemoved: code.removed };
    } catch (e) {
      const message = (e as Error).message || String(e);
      const known = e instanceof AdvisorClientError;
      this.opts.emit({
        type: "advisor_error",
        request_id: requestId,
        message,
        status: known ? e.status : null,
        latency_ms: known && e.latencyMs !== null ? e.latencyMs : Math.max(0, now() - start),
      });
      this.log({ ...record, error: message });
      return null;
    }
  }

  private log(record: AdviceRecord): void {
    try {
      this.opts.log?.(record);
    } catch {
      // The log is a convenience; events.jsonl is the record.
    }
  }
}
