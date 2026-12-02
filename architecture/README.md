Qwen3.8-27B is now the default local model. See [Qwen setup and verification limits](docs/QWEN.md). The offline examples below explicitly use a test double.

# Scientific workflow validation and repair — P and B1–B5

**For a fresh installation, start with [START_HERE.md](START_HERE.md).**

A runnable research pilot for repairing **existing Python workflows**, supplied with tested function schemas and a workflow specification. Implements P and the five agreed baselines B1–B5. See [baseline implementation and verification](docs/BASELINES.md). This is not natural-language workflow generation, a completed benchmark, or evidence that an LLM improves repair accuracy.

## What has actually been built

- Six workflows: climate and electrical power, each with linear (3 nodes), branching/merging DAG (5), and cyclic (5) structures. DAG branches run in dependency order, not concurrently.
- Test 1 compares structure, named arguments, numeric type, fixed shape, units, and physical meaning. It rejects unsupported or incomplete expressions rather than guessing.
- One OpenAI Responses API agent with bounded search, inspect, and edit tools. It edits the workflow and can generate affine connector artifacts. Scientific functions, schemas, specifications and private evaluation stay outside its write surface.
- Test 2 records function-level calls, arguments, intermediate outputs, and iterations and checks runtime contracts. Test 3 compares final outputs to a separate analytical oracle.
- Execution failure → same agent repairs → Test 4 regression → static recheck → rerun. No regression stage after initial static repair or successful execution. Every repair budget terminates.
- SQLite memory stores validated workflow/connector artifacts with evidence references. Exact code, dependency versions, schemas, fixture and specification identity are required. Retrieval is revalidated before the agent sees it.
- An analytical backend without third-party dependencies, plus an optional real-library backend using pandapower DC flow, MetPy temperature conversion and xclim temperature means. Separate smoke checks cover IEEE case9 and a SimBench network/profile set. Eleven real-library trials passed, including two repaired cyclic failures and three small data-backed cases.

The initial 21 unit/integration tests include 30 applicable controlled-fault subcases. Offline repair uses an explicitly labeled scripted test double. It does **not** measure LLM repair ability. The live OpenAI adapter is implemented and mock-tested; no live API request was made because `OPENAI_API_KEY` was absent.

## Run the small pilot

Python 3.10+ for the standard-library core; the scientific integration was tested with Python 3.12.16. From this directory:

```sh
python3 -m unittest discover -s tests -v
python3 -m pilot --case climate_cyclic --flaw loop
python3 -m pilot --case power_dag --flaw branch
python3 -m pilot --case climate_linear --flaw units
```

The default cyclic demo first executes an insufficient loop, then applies a scripted repair. Inspect `.state/runs/*.json` for the exact sequence, candidate versions, traces, provenance and metrics. Running it again demonstrates memory retrieval and revalidation. State is local and excluded from version control.

Use your own **supported-subset** workflow, explicit schemas and specification:

```sh
python3 -m pilot --case climate_linear --workflow examples/climate_linear.py --spec examples/climate_linear.json --schemas examples/schemas.json --flaw none
```

Schemas supplied on the command line must equal the installed, individually tested registry. To register a new scientific function, add its trusted implementation, schema, individual tests and independent workflow oracle first. The pilot is not a universal Python importer. An offline agent has canned example edits, so use it only to verify the supplied benchmark/control flow.

## Live OpenAI agent

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[openai]'
.venv/bin/python -m pilot --agent openai --model YOUR_AVAILABLE_MODEL --case climate_cyclic --flaw loop --repairs 2
```

The process reads the existing `OPENAI_API_KEY` environment variable. No credential files are loaded or written, and secrets are not printed or included in evidence. Set the model to one available to your account. The API client uses `store=False`, a 45-second request timeout, no automatic request retries, and at most eight response rounds per agent invocation. Public workflow source, schemas, specification, public function sources, public execution traces and memory candidates may be sent to OpenAI. Private oracle code, regression inputs/expected values and credentials are never passed through the tool boundary.

Each agent invocation can stage a complete source edit and an optional list of affine connectors. An example connector artifact is:

```json
{"name":"celsius_to_kelvin","from_unit":"degC","to_unit":"K","scale":1,"offset":273.15}
```

Call it as `k = celsius_to_kelvin(values=t)`. Compatible converters substitute for the specified converter node. The system derives the connector's shape and semantic schema from trusted unit definitions; it does not accept arbitrary schema claims. Numeric correctness is still independently tested. `prepare()` also renders Python connector source for export, but execution uses its bounded representation rather than evaluating generated source.

## Real scientific libraries and data

```sh
.venv/bin/python -m pip install -r requirements-science.lock.txt
.venv/bin/python integrations/science_smoke.py
.venv/bin/python integrations/run_scientific_pilot.py
.venv/bin/python -m pilot --agent offline --backend scientific --case power_cyclic --flaw loop
```

The lock file pins the 77 package versions installed for this run; it is not a hash-locked, cross-platform environment guarantee. Scientific integration results are in `evidence/library-smoke.json` and `evidence/scientific/summary.json`. Trusted wrappers adapt units and return simple numeric data; upstream library functions are unchanged. The core scientific workflow is a three-bus DC benchmark, not an AC IEEE or full SimBench time-series experiment.

Frozen data included:

| Source | Actual included subset | Classification / use |
|---|---|---|
| NOAA GHCN-Daily | USW00094728, 2019; 365 TMAX + 365 TMIN records | Station observations; blank quality flag required; missing values excluded; tenths °C converted to °C |
| OPSD release 2020-10-06 | First 24 UTC hourly rows in 2019; German reported actual load selected | Aggregated reported power-system data, not a measured load at a benchmark bus |
| NASA POWER | T2M, 2019-01-01–07, point 40.78°/-73.97° | MERRA-2-derived meteorological reanalysis; not station observations |
| SimBench | Installed benchmark network `1-LV-rural1--0-sw`; first 24 rows of 13 load profiles frozen | Benchmark/model inputs, not claimed 2019 observations |
| IEEE case9 | Installed pandapower network benchmark | AC convergence and power-balance smoke test |

The real-data trials use three NOAA TMAX values, three NASA T2M values, and two OPSD values. OPSD values are explicitly scaled by 1/100000 in MW for an abstract three-bus model; this is **not a model or validation of Germany's grid**. Climate workflows calculate simple statistics, not climate attribution or a year-long climate index. Synthetic fixtures are independently labeled and are not presented as observations.

`integrations/download_small.py` fetches the public source subsets and refuses to replace existing files. Each source includes a URL, selection, timestamp, saved-subset SHA-256 and streamed-content SHA-256. The OPSD stream is stopped after the selected rows; its streamed hash is explicitly not a full-source checksum. `freeze_data.py` parses local originals into immutable-by-convention JSON fixtures; output files are created exclusively. Tests verify hashes, extraction, quality filtering and provenance categories. Downloading is never an agent tool.

## Safety, evidence and research limits

See [architecture and security](docs/ARCHITECTURE.md), [extension plan and comparison protocol](docs/EXTENSION_PLAN.md), and [data and API sources](docs/SOURCES.md).

The restricted interpreter rejects imports, attributes, file/network access, arbitrary functions, comprehensions and unrestricted loops. It accepts only small assignments, named registered calls, bounded `for range`, and termination predicates. Source, syntax, numeric magnitudes, loops and calls have caps. Trusted scientific-library code runs locally; this is not an OS sandbox for arbitrary Python or hostile installed dependencies. Private tests are protected from the agent/tool and candidate-code interfaces, not from a human who can read this repository. Persistent memory hashes detect accidental alteration; they are not an adversarial attestation mechanism.

Evidence records candidate hashes/source, version identity, test outcomes, public trace, elapsed time, repair/execution counts, memory hits/revalidation, and API token/request/tool counts. Regression evidence includes only pass/fail and case counts. Input token counts are not costs; no billing estimate is invented. Reports and SQLite memory can contain scientific inputs and intermediate outputs, so retain/share them accordingly.

Baselines B1–B5 are now implemented and offline-verified; live model comparisons remain pending. No superiority, held-out generalization, full dataset coverage, or live LLM repair success is claimed.

## Plotting

The requested six-architecture error-versus-difficulty plotting scripts, CSV exporter, validation tests and offline example figures are now included. See [plotting instructions](plotting/README.md). Current suite: 33 passing tests.
