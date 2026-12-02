# Scope and next experiments

The first deliverable establishes the execution protocol on a small, runnable subset. It does not attempt every function combination from the four repositories.

1. Complete a live OpenAI trial when `OPENAI_API_KEY` is available. Freeze model identifier, settings, prompt and budget; retain safe response IDs/usage and validation evidence. Keep scripted runs outside LLM success statistics. Add pricing only from a dated pricing source.
2. Expand existing trusted wrappers into IEEE AC power-flow and SimBench profile workflows, preserving independently specified bus ordering, base power, timestamp alignment and network provenance. The current IEEE/SimBench checks are smoke tests, not workflow repair experiments.
3. Expand data: more OPSD 2019 hours/countries and NOAA stations, explicit quality/missingness/alignment policies, and NASA POWER comparison data. Preserve observations versus reanalysis and benchmark distinctions. Choose selections before testing; never choose them to favor P.
4. Add more connector primitives and semantic rules: field/argument mappings, well-defined reshapes, dimensional unit conversions, temporal aggregation and station/bus identifiers. Reject irreversible or scientifically ambiguous mappings until a specification supplies a policy.
5. Freeze separate development and held-out workflow/connector families, faults, oracle versions and datasets. Have another researcher review the oracles and fault labels. Current semantic and branch labels sometimes share the same mutation; they are not independent fault families for statistical inference.
6. Add cross-workflow memory retrieval keyed by compatible signatures plus full revalidation. Compare cold and warm memory explicitly; do not let held-out solutions leak into memory. Add stale dependency/schema tests and separate connector retrieval evaluations.
7. For arbitrary repository Python, replace the bounded interpreter with an independently reviewed isolated worker: no network, no secrets/private tests mounted, read-only originals, temporary writable scratch, CPU/memory/process/file limits and hard wall timeout. Never relax the current interpreter whitelist to emulate a sandbox.
8. The agreed baselines below are now implemented (see BASELINES.md). Next run controlled live comparisons with a common external scorer, data, candidate restrictions, model and budget. Keep P's internal tests out of B1–B3.

| Label | Planned architecture |
|---|---|
| B1 | Direct execution, no analysis or repair |
| B2 | One-shot LLM, no dedicated analysis or execution-feedback repair |
| B3 | LLM + execution feedback only |
| B4 | Repository tools + feedback, no schema-first stage |
| B5 | Schema-first + tools + feedback, no persistent memory |
| P | Full implementation in this repository |

Report final independent correctness, successful repair rate, false acceptance/rejection, preservation of required scientific calls, regression failures, attempts, token usage, elapsed time, function-call count, memory hit/validated-hit rates and failure stage. Report results by domain, structure and flaw family. Pair trials on the same inputs and fault seeds. Confidence intervals and independent test-set size are needed before making comparative claims.

Prior-chat reuse: inspected the supplied `Agentic_Connector_Handoff.zip` README/HANDOFF and the other archive's file listing. The older handoff used Ollama and approval gates; it was not imported as runnable code or evidence for this implementation. The new agreed scope supersedes those policies and the earlier natural-language generation proposal. No PDF-derived results are attributed to this pilot.
