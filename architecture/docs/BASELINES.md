# Implemented baseline architectures

B1–B5 are now implemented in `pilot/baselines.py`. This supersedes the earlier “baselines deferred” notes. P remains in its original orchestration module.

| Architecture | Actual execution path |
|---|---|
| B1 | Direct bounded execution; no agent, analysis or repair |
| B2 | One LLM request without repository tools → execution; no repair retries |
| B3 | LLM without repository tools → execution → runtime-error feedback → bounded repair |
| B4 | Tool-equipped LLM → execution with white/black tests → feedback → repair → regression → rerun; no initial schema-first report |
| B5 | Static analysis → tool-equipped LLM → execution with white/black tests → repair → regression → static recheck → rerun; no memory |

All baselines omit persistent memory. B1–B3 use a separate safety-only interpreter: it does not invoke schema compatibility analysis, white-box instrumentation or the black-box oracle internally. Runtime success with a wrong answer stops B3; the external scorer can subsequently mark the answer incorrect, but does not send that result back for repair. B4 uses the existing checked execution mechanism, including interpreter contract admission, but has no separate initial schema-first analysis stage or static report in its agent context. B5 matches P with memory removed.

A shared safety restriction is not a research analysis stage: arbitrary imports, attributes, shell/file access and unbounded loops remain prohibited even in B1. B1–B3 execute bounded loops normally; exhausting a finite range is not itself a runtime exception. This permits the external evaluator to detect silently wrong loop outcomes.

Run from the project directory:

```sh
python3 -m pilot --architecture B1 --case power_linear --flaw none
python3 -m pilot --architecture B4 --case climate_cyclic --flaw loop
python3 integrations/verify_baselines.py
python3 -m unittest discover -s tests -v
```

For a live model, supply `--agent openai --model YOUR_AVAILABLE_MODEL` and an existing environment credential. B2/B3 use `NoToolsOpenAIAgent`; B4/B5 use the same bounded repository-tool agent as P. B1 ignores agent selection and needs no credential. Same workflow/specification/model choices and repair bounds should be used across later comparisons. B2 is intentionally one-shot; B1 has zero model calls.

Verification: 29 tests pass, including the original 21. New tests cover all 30 baseline/domain/structure combinations, exact stage order, one-shot limits, feedback isolation, retry exhaustion, safety restrictions and a mocked tool-free API request. A separate 180-run matrix covers clean and controlled flawed cases across five baselines. It uses identity-first scripted edits, then a prewritten repair, so failures and successes are expected conformance outcomes—not estimates of LLM capability. Raw reports retain events, candidates, hashes, provenance and metrics.

Live LLM baseline performance remains unverified. No key was supplied and no live requests were made. Larger held-out experiments and statistical comparison are still future work. Real-library baseline runs can be selected with `--backend scientific`; the saved 180-run matrix uses the analytical backend.

The default local backend is now Qwen3.8-27B (`--agent qwen`); see [Qwen setup](QWEN.md). B2/B3 use `NoToolsQwenAgent`, while P/B4/B5 use `QwenAgent`. Neither adapter needs an API key. OpenAI remains an explicitly selected optional adapter.
