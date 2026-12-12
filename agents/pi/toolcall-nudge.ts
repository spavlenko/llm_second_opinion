// Nudges the executor when it writes a tool call as text (Qwen's `<tool_call><function=…>` form)
// that the model server did not parse into a real tool call. Without this, pi takes the text as
// the final answer and the run ends with the work undone (4 of 62 executor runs in calibration).
// The turn gets a short notice and one more model request, at most LSO_NUDGE_MAX times per
// run; every nudge is logged to LSO_NUDGE_LOG. A turn with neither a tool call nor any text
// (Qwen thinking at length, then stopping: 36 of 593 logged runs ended so, nearly all with an
// empty patch) is nudged the same way on its own budget, LSO_NUDGE_EMPTY_MAX: Qwen stalls
// repeatedly in a run (json-2225: 4 stalls in 16 turns) and resumes after each nudge. Loaded
// for every arm, so all arms are equal.
import { appendFileSync } from "node:fs";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const TEXT_TOOL_CALL = /<tool_call>|<function=[\w.-]+>/;
const THINKING_ECHO_MIN_CHARS = 2000;
const NOTICE =
	"Your last message contained a tool call written as text (for example `<tool_call>` or " +
	"`<function=...>`). It was not executed. Call tools through the tool interface, not in text.";
const EMPTY_NOTICE =
	"Your last turn ended without a tool call or a reply. Continue the task: call a tool, or say that you are done. " +
	"Keep your thinking short: take the next small step with one tool call, then think again on its output.";
const STALL_NOTICE =
	"Your last turn hit a reasoning/output cutoff without executing a tool call. " +
	"Do NOT repeat long derivations in one turn: immediately take one concrete action with a tool call (for example write or run a small probe script), then reason from its output.";

export default function (pi: ExtensionAPI) {
	const max = { text_tool_call: Number(process.env.LSO_NUDGE_MAX ?? "3"), empty_turn: Number(process.env.LSO_NUDGE_EMPTY_MAX ?? "10") };
	const log = process.env.LSO_NUDGE_LOG;
	let turn = 0;
	const used = { text_tool_call: 0, empty_turn: 0 };
	let nudges = 0;
	pi.on("turn_end", async (event, ctx) => {
		turn += 1;
		const message = event.message as { stopReason?: string; content?: unknown };
		if (ctx.signal?.aborted || message.stopReason === "aborted" || message.stopReason === "error") return;
		const content = Array.isArray(message.content)
			? (message.content as { type?: string; text?: string; thinking?: string }[])
			: [];
		if (content.some((c) => c.type === "toolCall") || event.toolResults?.length) return;
		const text = content.map((c) => (c.type === "text" ? (c.text ?? "") : "")).join("\n");
		const thinking = content.map((c) => (c.type === "thinking" ? (c.thinking ?? "") : "")).join("\n");
		// TensorFold loop_guard aborts runaway reasoning mid-sentence with stopReason="stop" and
		// copies `thinking` verbatim into `text`; stopReason="length" with no tool call also cuts short.
		const thinkingStall =
			message.stopReason === "length" ||
			(thinking.trim().length >= THINKING_ECHO_MIN_CHARS && text.trim() === thinking.trim());
		const kind = TEXT_TOOL_CALL.test(text)
			? "text_tool_call"
			: !text.trim() || thinkingStall
				? "empty_turn"
				: null;
		if (!kind || used[kind] >= max[kind]) return;
		used[kind] += 1;
		nudges += 1;
		if (log) {
			const record = {
				turn,
				nudge: nudges,
				kind: thinkingStall ? "thinking_stall" : kind,
				ts: Date.now() / 1000,
				excerpt: text.slice(0, 300),
			};
			appendFileSync(log, `${JSON.stringify(record)}\n`);
		}
		const notice = kind === "text_tool_call" ? NOTICE : thinkingStall ? STALL_NOTICE : EMPTY_NOTICE;
		return {
			entries: [{ type: "custom_message", customType: "lso-nudge", content: notice, display: true }],
			continue: true,
		};
	});
}
