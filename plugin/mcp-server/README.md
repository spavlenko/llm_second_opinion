# `@llm-second-opinion/mcp-server`

Zero-dependency stdio MCP server wrapping `@llm-second-opinion/advisor-core` (`H-check` two-hypothesis falsifier, unforgeable zero-code telemetry, deterministic surrogate redaction, and `L1.5` `SKELETON` clarify).

## Build

```sh
cd plugin && pnpm build
```

## Example MCP Config (Antigravity, Claude Code, Cursor, Codex)

```json
{
  "mcpServers": {
    "llm-second-opinion": {
      "command": "node",
      "args": ["/path/to/llm_second_opinion/plugin/mcp-server/dist/server.js"],
      "env": {
        "LSO_ADVISOR_URL": "https://openrouter.ai/api/v1",
        "LSO_ADVISOR_API_KEY": "sk-or-v1-...",
        "LSO_ADVISOR_MODEL": "z-ai/glm-5.3",
        "LSO_LEVEL": "L1",
        "LSO_SURROGATES": "true",
        "LSO_CLARIFY": "true",
        "LSO_TEST_COMMAND": "pytest"
      }
    }
  }
}
```

For a **$0 local self-critic / on-prem setup** (e.g. your Mac Studio), point `LSO_ADVISOR_URL` at `http://192.168.7.101:18650/v1` and `LSO_ADVISOR_MODEL` at `GLM-5.3-Flash-abliterated-TFQ3`.

## Tools

- `second_opinion_consult`: Redacts your two competing hypotheses (`hypothesis_a`, `hypothesis_b`), `local_precedent`, and `question`, attaches harness telemetry, and returns a telemetry check + crucial A-vs-B experiment + two breakage probes.
- `second_opinion_record`: Records local `test_run`, `edit`, `command`, or `turn` observations so telemetry (`Red->Green`, post-edit test check, diff footprint) stays grounded and evaluates `risk_gate` / `local_finish_gate`.
- `second_opinion_status`: Reports remaining consult budget, redaction level, and current telemetry.
