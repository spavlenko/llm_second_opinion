Ask a senior engineer to falsify your current hypothesis and suggest edge-case probes. They see
only what you write here, harness-computed telemetry, and the latest build/test output (no repo
source code). You have {{max_consults}} consults. Write in plain words and tiny made-up examples;
do not paste repository code.

Arguments, each under {{field_target_words}} words:
- hypothesis_a: your primary root-cause hypothesis and planned change (where and why).
- hypothesis_b: the strongest alternative cause or location you saw in the repo that could also
  explain the symptoms.
- local_precedent: how sibling functions, callers, or tests in this repo handle the same case,
  with counts (e.g. "3 of 4 sibling parsers return None; 1 raises ValueError"). Say "none found"
  and where you looked if none exists.
- tried: what you ran to reproduce the bug, expected vs actual output, and what you ruled out.
- question: one specific falsification question comparing A vs B or asking what could break.
