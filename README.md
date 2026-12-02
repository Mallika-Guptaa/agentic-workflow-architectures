# Evaluating Agentic AI Architectures for Scientific Workflows

Code, data, results, and paper source for the class project
"Evaluating Agentic AI Architectures for Scientific Workflows" (Oregon State University).

The study compares six architectures (B1–B5 and P) that **construct** a workflow from a
repository of unchanged scientific functions (PyPSA and PYPOWER) by writing only the
integration code. Nine electric power workflows are used, three each at the
linear (L1), branching/merging (L2), and cyclic (L3) complexity levels.
The LLM is Qwen3.8-27B with greedy decoding.

| Research question | Experiment | Result folders |
|---|---|---|
| RQ1 (baselines B1–B3 vs. B4, B5, P) | 504 runs, 2 repairs | 9 `construct-*` folders in the "Main grid" table below |
| RQ2 (ablation: schema-first static analysis, B5 vs. B4) | same 504 runs | same |
| RQ3 (repair budget: 2 vs. 6) | 99 failed runs continued to 6 repairs | 6 `construct-*` folders in the "Continuation" table below |

---

## 1. What is part of the class project

The repository also contains material from an earlier pilot. **The class project consists of:**

| Path | What it is |
|---|---|
| `architecture/construct/` | **The implementation of all six architectures** (see section 2) |
| `architecture/construct/references/` | Private ground truth: reference implementations, output observers, and correctness checks for each workflow (never shown to the LLM) |
| `architecture/tests/test_construct.py` | Unit tests for the construction framework |
| `workflow-inputs/L1-A` … `L3-C` | The nine workflow bundles: specification (`workflow.json`), selected function source (`functions.py`, `upstream/` at pinned commits), CWL schemas and scientific contracts (`schemas/`), input data (`dataset input/`), and dependency locks |
| `hpc/run_construct.py` | Experiment driver (one Slurm job = one or more tasks × architectures × repeats) |
| `hpc/submit_construct.sh`, `hpc/construct.sbatch`, `hpc/common.sh`, `hpc/site.env` | Slurm submission scripts and site settings |
| `hpc/validate_references.py` | Checks that every reference passes its own checks on all task and regression inputs |
| `hpc/analyze_construct.py` | Aggregates results and draws the paper figures |
| `results/construct-<JOBID>/` | Raw results of every run reported in the paper |
| `logs/qwen-construct-<JOBID>.{out,err}` | Slurm logs of those jobs |
| `paper/` | LaTeX source, bibliography, and figures of the final report |
| `env/` | Exact package versions of the two Python environments used |

**Not part of the class project (earlier pilot, kept because shared code depends on it):**
`architecture/pilot/` (except `qwen_model.py`, which loads the model and is used by the
construction experiment), `architecture/examples`, `architecture/fixtures`,
`architecture/integrations`, `architecture/plotting`, `architecture/evidence`,
`architecture/docs`, `hpc/run_pilot.py`, `hpc/run.sbatch`, `hpc/submit.sh smoke|matrix`,
and `README_FIRST.md` (instructions for that pilot). `verify_package.py` and `MANIFEST.json`
are an integrity check of the original package; the job scripts still call it.

## 2. Code map: `architecture/construct/`

| File | Role |
|---|---|
| `bundle.py` | Loads a workflow bundle (specification, schemas, contracts, function code) |
| `variants.py` | Builds the 28 tasks: network (`case30`/`case118`) × variant (`clean`/`unit_kw`, the unit trap) and the private regression inputs |
| `static.py` | Shared safety policy (all architectures) and Test 1: schema-first static report and admission check (B5, P) |
| `executor.py`, `child.py` | Run a candidate in a separate process with a 600 s limit; Test 2 (white-box call tracing), Test 3 (black-box checks), Test 4 (regression) |
| `naive.py` | B1: mechanical composition without an LLM |
| `agents.py` | LLM agents: one-shot / runtime-feedback (B2, B3) and tool-using agent with inspect/search/edit tools (B4, B5, P) |
| `arch.py` | The six architectures, the repair loop, validated memory (P), and resumption for the RQ3 continuation |
| `references/<ID>_reference.py`, `<ID>_observer.py`, `<ID>.py` | Per workflow: reference implementation, observable extraction, and correctness checks |

## 3. Requirements

- A Slurm cluster with one GPU of at least 80 GB (we used one NVIDIA H200 on the OSU `dgxh` partition).
- Python 3.12, internet access for the one-time setup, and about 100 GB of free disk space.
  The model weights are about 56 GB.
- Edit `hpc/site.env` for your cluster (partition, account, Python module).

## 4. Setup (one time)

All installations stay inside the repository under `runtime/` (ignored by git).

```sh
# (a) GPU environment + model download (pinned Qwen/Qwen3.8-27B revision 37561816e66b5b9153b1b64c10968c18c1e6f4a0)
bash hpc/submit.sh prepare          # Slurm CPU job: runs hpc/setup.sh

# (b) Science environment used to execute candidate workflows (PyPSA v1.4.0, PYPOWER c7f1cf5)
python3.12 -m venv runtime/science-venv
runtime/science-venv/bin/python workflow-inputs/L2-C/setup_environment.py
#   L2-C uses both libraries, so this installs both from the pinned sources in upstream/.
#   The exact package versions we used are listed in env/science-venv-freeze.txt.

# (c) Checks
runtime/venv/bin/python hpc/validate_references.py          # every reference passes its own checks (28 tasks)
(cd architecture && ../runtime/science-venv/bin/python -m unittest tests.test_construct)
```

## 5. Reproducing the experiments

Each command submits one Slurm GPU job; results go to `results/construct-<JOBID>/`.
The first argument is the time limit (our longest job took 3 h 23 min).

**Main grid (RQ1, RQ2): 9 jobs, one per workflow, 504 runs in total.**
All six architectures, 3 repeats, 2 repairs, 8 tool rounds per agent call
(the defaults of `run_construct.py`).

```sh
C="--cohort construct-power-v5-grid --repeats 3 --repairs 2"
bash hpc/submit_construct.sh 06:00:00 $C --tasks L1-A:case30:clean L1-A:case30:unit_kw L1-A:case118:clean L1-A:case118:unit_kw
bash hpc/submit_construct.sh 06:00:00 $C --tasks L1-B:case30:clean L1-B:case30:unit_kw L1-B:case118:clean L1-B:case118:unit_kw
bash hpc/submit_construct.sh 06:00:00 $C --tasks L1-C:case30:clean L1-C:case30:unit_kw L1-C:case118:clean L1-C:case118:unit_kw
bash hpc/submit_construct.sh 06:00:00 $C --tasks L2-A:case30:clean L2-A:case30:unit_kw L2-A:case118:clean L2-A:case118:unit_kw
bash hpc/submit_construct.sh 06:00:00 $C --tasks L2-B:case30:clean L2-B:case30:unit_kw L2-B:case118:clean L2-B:case118:unit_kw
bash hpc/submit_construct.sh 06:00:00 $C --tasks L2-C:case30:clean L2-C:case118:clean
bash hpc/submit_construct.sh 06:00:00 $C --tasks L3-A:case30:clean L3-A:case30:unit_kw
bash hpc/submit_construct.sh 06:00:00 $C --tasks L3-B:case30:clean L3-B:case30:unit_kw
bash hpc/submit_construct.sh 06:00:00 $C --tasks L3-C:case30:clean L3-C:case30:unit_kw
```

**Repair-budget continuation (RQ3).** Every run that failed after using both repairs is
continued from its saved state for up to four more repairs (6 in total). Pass the main-grid
result folders of the workflows to continue:

```sh
C="--cohort construct-power-v5-r6c --architectures B3 B4 B5 P --repairs 6 --old-repairs 2"
bash hpc/submit_construct.sh 06:00:00 $C --continue-from results/construct-<L1-A job> results/construct-<L2-A job>
# ... and likewise for L2-B, L2-C, L3-A, L3-B, L3-C (see the table below)
```

Runs that succeeded, B1/B2 runs, and B3 runs that stopped because their code executed are
not continued; their 2-repair outcome also counts as their 6-repair outcome.

**Figures and numbers.** Put your job IDs into `MAIN` and `CONTINUATION` at the top of
`hpc/analyze_construct.py` (they currently hold ours), then run:

```sh
runtime/venv/bin/python hpc/analyze_construct.py --out paper/figures
```

This writes `metrics_by_level.pdf`, `unit_trap.pdf`, `repair_budget.pdf`, and
`summary.json` (every plotted number). Any Python with matplotlib works.

**Note on determinism.** Greedy decoding on the GPU was not fully deterministic in our runs:
identical prompts sometimes produced different code. A rerun will therefore give close but
not identical numbers. The exact results reported in the paper are in `results/`.

## 6. Results reported in the paper

Run `hpc/analyze_construct.py` as above to regenerate every number and figure from these
folders. Each folder contains `manifest.json` (settings, model revision, run list),
`scores.csv` (one row per run), `runs/<run_id>.json` (full run report: every candidate
workflow, test results, feedback, and repairs), and `agent-traces/` (the LLM conversations).

**Main grid (cohort `construct-power-v5-grid`, 2 repairs)**

| Workflow | Level | Job / folder | Runs |
|---|---|---|---|
| L1-A | L1 | `construct-22195724` | 72 |
| L1-B | L1 | `construct-22195350` | 72 |
| L1-C | L1 | `construct-22195351` | 72 |
| L2-A | L2 | `construct-22195352` | 72 |
| L2-B | L2 | `construct-22195725` | 72 |
| L2-C | L2 | `construct-22196187` | 36 |
| L3-A | L3 | `construct-22195355` | 36 |
| L3-B | L3 | `construct-22196680` | 36 |
| L3-C | L3 | `construct-22195357` | 36 |

**Continuation to 6 repairs (cohort `construct-power-v5-r6c`)**

| Job / folder | Continues | Runs |
|---|---|---|
| `construct-22196990` | L1-A, L2-A | 13 |
| `construct-22196991` | L2-C | 19 |
| `construct-22196992` | L3-A | 9 |
| `construct-22196993` | L3-B | 13 |
| `construct-22196994` | L3-C | 16 |
| `construct-22197053` | L2-B | 29 |

**Runs not included.** Four earlier grid jobs were discarded and rerun, and are not part of
this repository:
- L1-A, L2-B, and L3-B: two errors in our own correctness checks rejected valid outputs
  (complex numbers in the record format allowed by the schemas, and demand changes written to
  PyPSA's time-varying load table). Both were fixed in `references/`, and the workflows were rerun.
- L2-C: the job crashed because of a GPU driver fault.

Earlier smoke-test and pilot jobs are also omitted.

## 7. Main findings

| Arch | L1 Exec / Corr | L2 Exec / Corr | L3 Exec / Corr |
|---|---|---|---|
| B1 | 100 / 50 | 0 / 0 | 33 / 0 |
| B2 | 69 / 36 | 40 / 0 | 33 / 17 |
| B3 | 100 / 67 | 87 / 3 | 56 / 17 |
| B4 | 100 / 92 | 70 / 30 | 56 / 44 |
| B5 | 100 / 100 | 60 / 30 | 44 / 28 |
| P  | 100 / 100 | 67 / 27 | 50 / 22 |

Values are execution success and correctness, in %, with 2 repairs. With 6 repairs, only one
more run became correct. P ran with an empty memory in every trial, so it behaves the same
as B5, and memory was not evaluated. See `paper/main.tex` for the full analysis.
