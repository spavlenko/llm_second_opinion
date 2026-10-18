# LinkedIn draft (final; numbers from docs/results-final.md)

Can a cloud model give a local coding agent a useful second opinion, when the code itself
must stay on your machine?

I tested this on real C++ bugs from Multi-SWE-bench (fmt, nlohmann/json, simdjson, Catch2),
offline. A local Qwen 27B agent does all the work. Kimi K3 in the cloud never sees a file: it
reads only the issue, the agent's written reports and the latest build or test output.

Hints alone did not beat three free local attempts. What helped on my tuning tasks was a
protocol: the agent investigates and reports before its first edit, runs the experiment Kimi
proposes, and files a closing report that Kimi reviews before the agent stops.

The results:

1. On 20 held-out tasks (80 paired runs): 19% → 29% resolved, +10 points (95% CI +2 to +19).
   On logic bugs +17 points.

2. Then the pre-registered test on 63 fresh tasks: 35% alone, 33% with the advisor. No gain.

The held-out tasks were screened as tasks where the agent alone fails and Kimi with full access
succeeds. That screen favoured the advisor. The fresh tasks were not screened, and the gain
was gone.

Why? I read all 27 runs where only one side succeeded:
- In 7 of 15 advisor wins, Kimi asked for a check that caught a real error.
- In 6 of 12 losses, Kimi approved or chose the wrong design. Without the code, it judges the
  report, and a well-written report of a wrong fix gets approved.

The two effects cancel. Advice cost about $0.10 per task.

Lessons:
- Screened tasks make a good tuning set and a bad estimate. Pre-register the test.
- A blind advisor is good at "show me the evidence" and bad at "this design is right".
- Read what your advisor actually sees before you tune what it says.

The harness (Python + MLflow, a TypeScript pi extension for the advisor), the data and the
paper draft are open-source: <repo link>

#LLM #AIAgents #SoftwareEngineering #Privacy #MLflow
