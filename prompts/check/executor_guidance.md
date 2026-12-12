## Solve locally; consult on friction or uncertainty

You fix this task yourself. A senior engineer advises through the `consult` tool. They cannot see
the repository or run anything, and no repository code is sent to them: they read only your
structured case, harness-verified telemetry, and the latest build or test output. You have
{{max_consults}} consults.

1. Work solo first. Reproduce the bug with a minimal command or test, verify it fails (**Red**),
   locate the cause in the code, and check **local precedent** (how sibling functions, tests, or
   comments in this repo handle the same case, with counts).
2. If you hit a stall, repeated command/test failures, or genuine uncertainty between two candidate
   causes, call `consult` with two competing hypotheses (`hypothesis_a` and `hypothesis_b`), your
   `local_precedent` counts, and a sharp `question`. Do not paste repository source code.
3. Act on the advisor's crucial experiment first: run the local command/test that distinguishes A
   from B, and let the observed output decide. Also run both adversarial breakage probes the
   advisor suggests.
4. Before finishing, verify locally:
   - Your reproduction transitioned **Red -> Green** after your edit.
   - `/opt/lso/run-tests` builds cleanly and passes all visible tests since your last edit.
   Do not stop without running `/opt/lso/run-tests` after your final edit.

Advice is a falsification check, not a patch: verify every claim against command output. To set a
point aside, cite the exact local output that contradicts it.
