Qwen3.8-27B is now the default local model. See [Qwen setup and verification limits](docs/QWEN.md). The offline examples below explicitly use a test double.

# Colleague handoff — start here

This package contains the implemented research pilot: architecture P, baselines B1–B5, six workflows and their schemas/specifications, controlled flawed workflow files, frozen data subsets with provenance, tests, and recorded evidence.

## First run (no API key, no downloads)

Install Python 3.10 or later; Python 3.12 is recommended for the scientific dependencies. Extract the ZIP, open a terminal in the extracted `workflow-pilot` directory, then run:

```sh
python scripts/verify_package.py
python -m unittest discover -s tests -v
python -m pilot --agent offline --architecture P --case climate_cyclic --flaw loop
python -m pilot --agent offline --architecture B1 --case power_linear --flaw none
python -m pilot --agent offline --architecture B5 --case climate_cyclic --flaw loop
```

Use `python3` if that is your Python command. These commands work from the extracted directory; no original user's paths are required. The offline agent uses prewritten edits, so these runs validate software behavior rather than LLM repair performance. Runs write evidence under `.state/runs`; P also creates `.state/memory.sqlite`. B1–B5 do not use memory.

## Full scientific dependencies

Create a virtual environment and install the pinned packages:

```sh
python -m venv .venv
```

On macOS/Linux, activate with `source .venv/bin/activate`. On Windows PowerShell, use `.venv\Scripts\Activate.ps1`. Then:

```sh
python -m pip install -r requirements-science.lock.txt
python integrations/science_smoke.py
python integrations/run_scientific_pilot.py
python -m pilot --agent offline --backend scientific --architecture P --case power_cyclic --flaw loop
```

Internet is needed to install dependencies. Their source code/binaries are not vendored in this ZIP. Versions are pinned from the tested macOS/Python 3.12 environment; availability on other platforms may differ. Run from this extracted project rather than installing a standalone wheel, because examples and datasets live beside the package.

## Actual LLM execution

The implemented automation supports the OpenAI API. Have the colleague configure their own `OPENAI_API_KEY` in their environment; never put credentials in shared files. After dependency installation:

```sh
python -m pilot --architecture B2 --agent openai --model YOUR_AVAILABLE_MODEL --case climate_linear --flaw units
python -m pilot --architecture P --agent openai --model YOUR_AVAILABLE_MODEL --case climate_cyclic --flaw loop
```

Model calls may incur charges. `YOUR_AVAILABLE_MODEL` must be replaced with an accessible model name. No API credentials, ChatGPT login tokens, or user configuration are included.

A single real ChatGPT-authenticated Codex one-shot repair succeeded locally; its prompt, response schema, candidate and evaluator results are in `evidence/chatgpt-trial/`. This is a feasibility observation. A reusable ChatGPT-authenticated adapter for all architectures and unattended cloud execution have not been completed. Do not count it as a full B2 or cloud benchmark.

## Package map

| Folder/file | Contents |
|---|---|
| `pilot/engine.py` | Main P orchestration |
| `pilot/baselines.py` | B1–B5 execution paths |
| `pilot/agent.py` | OpenAI tool agent, tool-free agent, offline test double |
| `pilot/language.py`, `contracts.py`, `connectors.py` | Restricted execution, schemas and connectors |
| `pilot/evaluator.py` | Independent output oracle and private regression cases |
| `pilot/memory.py` | Version-aware validated artifact storage |
| `pilot/science.py`, `scientific_backend.py` | Analytical functions and trusted library adapters |
| `examples/` | Six canonical workflows, specifications and schemas |
| `examples/flawed/` | Thirty materialized controlled-fault workflows and index |
| `fixtures/` | Frozen analytical, NOAA, OPSD, NASA POWER and SimBench subsets |
| `fixtures/downloaded/` | Retrieved source subsets and provenance |
| `integrations/` | Data extraction/download and scientific/baseline verification runners |
| `tests/` | Automated verification suite |
| `evidence/` | Historical results, validation logs and live Codex trial evidence |
| `docs/` | Architecture diagram, baseline definitions, extension plan and attribution |
| `MANIFEST.json` | SHA-256 checksums of packaged files |

## Scope and interpretation

The included real data are small pilot subsets, not complete datasets: one NOAA station/year (730 TMAX/TMIN values), 24 OPSD hourly rows, seven NASA POWER daily T2M values, and 24 SimBench profile rows for 13 loads. NASA meteorology is reanalysis; NOAA is station observations; SimBench and IEEE cases are benchmarks. See README and source provenance for exact selections and OPSD benchmark scaling.

33 automated tests and 180 offline baseline runs were verified before handoff. Eleven real-library workflow trials passed earlier. Recorded evidence is historical and carries the code identity at execution; a fresh installation can produce different identifiers and timings. No comparative LLM performance graph or completed held-out experiment is included.

Private evaluator files are shipped for your colleague to run evaluation. They must remain outside the model's allowed tools/prompts during research trials. This package protects that boundary through its configured tools; a human with the ZIP can read all files.

See `docs/BASELINES.md` for current baseline status. Older evidence reports that say baselines were deferred describe an earlier version. See `docs/SOURCES.md` for data and third-party attribution; this package does not grant additional rights to upstream data or libraries.

## Plot the requested comparison

Plotting code is included in `plotting/`. See `plotting/README.md` for the scoring definition, input format and live-experiment instructions. A labeled offline demonstration is saved in `plots/offline-demo/`.

```sh
python -m pip install matplotlib
python plotting/plot_errors.py --input evidence/plot-demo/scores.csv --output plots/my-output
```

This creates PNG, SVG and PDF figures with Linear/DAG/Cyclic on the x-axis, average failed independent checks on the y-axis, and B1–B5 plus P as the six series. It also exports the numeric summary. The included example is scripted; real model comparison results must be supplied separately.
