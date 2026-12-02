# Verified deliverable

- Standard-library test suite: **21 passed**, including individually tested function contracts, six structural/domain combinations, **30 applicable injected-fault subcases**, security rejections, private-tool boundaries, exact repair/regression ordering, retry exhaustion, generated connectors, OpenAI adapter mocks, memory integrity/revalidation/version invalidation and real-data extraction/checksums.
- Scientific-backend trials: **11/11 passed**: six synthetic workflow cases, two synthetic cyclic failure→repair cases, and three small data-backed linear cases. See `scientific/summary.json` and its referenced run evidence. Repair uses `scripted-test-double`, not an LLM.
- IEEE case9: AC convergence and power balance passed.
- SimBench `1-LV-rural1--0-sw`: AC convergence passed; absolute load-profile table is 35136×13; first 24 rows frozen separately as a benchmark fixture without a claimed observation year.
- MetPy potential-temperature identity and xclim mean-temperature check passed.
- Cold and warm cyclic demos passed; warm run retrieved one candidate and revalidated it before exposing it to the agent.
- Explicit schema-file CLI invocation passed.
- Installed scientific/API package versions: `library-smoke.json`; full environment pin set: `../requirements-science.lock.txt`.
- **No live OpenAI API call was made.** Environment credential was absent. Mock API interaction is not a live model validation or repair-performance result.
- No B1–B5 experiments, full-year OPSD study, multi-station NOAA experiment, full NASA comparison, or superiority claim.

The entire output is a bounded pilot. The nine initial scientific success trials and earlier local demo evidence are retained as run history; the current summary selects the eleven final trials. Different source identities in older reports represent actual earlier versions, not interchangeable validation evidence.
