# OSU HPC upload package — Qwen pilot

**This ZIP is prepared for the OSU College of Engineering Slurm cluster shown in your screenshot.** It contains code, model-download configuration, all nine finalized workflow/data input bundles, job scripts, plotting code, and verification tests. It contains no model weights, API keys, or installed environment.

**What runs now:** one live Qwen repair trial on the existing analytical power pilot, or an optional pilot comparison across B1–B5 and P. **What does not run yet:** the final nine PyPSA/PYPOWER workflows. Their inputs are included under `workflow-inputs/`; connecting them to the runner and independently validating the complete workflows is still outstanding. Pilot plots must not be presented as results for those nine workflows.

## Upload, extract and start

Upload `hpc-workflow-experiment.zip` to `~/hpc-share` using your existing SSH file-transfer application. In the server terminal shown in the screenshot, run:

```sh
cd ~/hpc-share
unzip hpc-workflow-experiment.zip
cd hpc-workflow-experiment
bash hpc/submit.sh smoke
```

This submits a CPU preparation job followed by a GPU smoke-test job with an `afterok` dependency. Preparation installs the Python environment, checks the package and tests, downloads the pinned official Qwen checkpoint, and verifies its hashes. The GPU job starts only after preparation succeeds. **Once Slurm returns the job numbers, you can disconnect or close the laptop.** A queued job may wait for resources; a returned job ID confirms submission, not execution.

The terminal in your screenshot uses a csh-style prompt; the commands above work there because the supplied scripts explicitly run with `bash`. No `source` or bash variable assignment is needed in your terminal.

If Slurm is not found, run `module load slurm`, then retry. If your account needs an explicit allocation, edit `ACCOUNT` in `hpc/site.env`. This is the Slurm department/research account, not your ONID login. An empty value uses the server's default. Check your available accounts/partitions with your HPC administrator if submission is rejected.

## Server defaults

- Installations, temporary files, caches and results stay inside this extracted folder on `hpc-share`. Your screenshot reports a 1.5 TB soft share quota, versus only 5.7 GB free in home. Do not extract/install the package in the small home allocation.
- Model: `Qwen/Qwen3.8-27B`, pinned source revision, BF16 safetensors, automatic device mapping, no remote Python. Approximately **55.6 GB** of model files; allow at least **100 GB free quota** for model, libraries, installation caches and output. This allowance is operational headroom, not a measured installation size.
- CPU preparation: `share`, 4 CPUs, 16 GB RAM, 4-hour limit.
- GPU trial: `dgxh`, one `h200`, 8 CPUs, 128 GB CPU RAM. Smoke limit: 2 hours; optional matrix limit: 12 hours. These are editable presets, not confirmed allocations. The preflight checks visible GPU memory and BF16 support before inference.
- Python 3.12 is recommended; 3.11–3.13 supported by these setup scripts. If none is available, set a site-provided `PYTHON_MODULE` or absolute `PYTHON_BIN` in `hpc/site.env`, then resubmit. The package does not guess OSU module version names.
- Internet access is needed during preparation for public packages and weights. GPU trials run with Hugging Face offline mode. If CPU compute nodes cannot access package/model sites, ask HPC support which preparation node is allowed; the same `bash hpc/setup.sh` can run there. No GPU inference runs on the submit host.

Official OSU references: [HPC overview](https://it.engineering.oregonstate.edu/hpc), [Slurm submission and partition instructions](https://it.engineering.oregonstate.edu/hpc/slurm-howto). These list `dgxh`, H200/H100 resources and batch submission. Your actual account permission, availability, drivers and installed modules cannot be verified from a quota screenshot.

## Check progress

```sh
bash hpc/status.sh
ls logs
ls results
```

Slurm logs are named `logs/qwen-prepare-JOBID.out/.err` and `logs/qwen-workflow-JOBID.out/.err`. Read one with `tail -n 60 logs/ACTUAL_FILENAME`. `PENDING` means queued, `RUNNING` means allocated; a completed/failed job disappears from `squeue`. Inspect finished jobs with:

```sh
sacct -u "$USER" --starttime today --format=JobID,JobName,State,ExitCode,Elapsed,MaxRSS
```

The quoted `$USER` form works in the common bash/csh login shells. If preparation fails, the dependent GPU job is cancelled or blocked instead of running with missing weights. Read the preparation error log, fix the setting and resubmit. To stop a specific job, use `scancel JOBID`.

GPU hardware/dependency/model checks are saved in `results/preflight-JOBID.json`. Resolved installed package versions are saved in `runtime/installed-packages.json`. Trial evidence is in `results/job-JOBID/`: `progress.json`, `manifest.json`, `runs/` and P's isolated memory database. A report with `success: false` is a failed trial; do not interpret a job's completion as scientific validation. The smoke job exits nonzero if its workflow does not validate. Infrastructure failures stop the cohort and leave it marked incomplete.

## Optional pilot comparison and graphs

After a successful live smoke test:

```sh
bash hpc/submit.sh matrix
```

Default: **18 live pilot trials** = three power structures × six architectures × one repeat, all with a controlled units fault. Edit `REPEATS` and optionally `DOMAINS="power climate"` in `hpc/site.env` to expand this pilot only. The scripts validate bounds and store settings in the experiment manifest.

The complete matrix automatically writes `scores.csv` and `plots/errors_by_difficulty.png`, `.svg`, `.pdf`, numeric summaries and plot metadata. X = linear/DAG/cyclic structural levels; Y = average failed independent output checks per final candidate, from 0 to 3; one line per architecture. These are not counts of distinct source defects. Only complete, paired cohorts can be plotted. A smoke trial alone does not produce the six-line comparison.

P uses a new persistent memory store per trial (cold condition) to prevent cross-trial leakage. This pilot does not measure the advantage of trained/warm memory. Do not make memory-benefit claims from it. Agents share the loaded model weights but keep separate budgets and histories. First-generation time includes model loading; latency comparisons need a separate warm-up protocol. No private oracle tests are given to the agent.

## Local verification and contents

```sh
python3 verify_package.py
python3 -m unittest discover -s tests -v
```

After intentional `hpc/site.env` changes, use `python3 verify_package.py --site-config-edited`; all other file checks remain strict. Setup and GPU jobs allow that one configuration edit automatically. To test packaging without a model/GPU (explicitly scripted, not experimental evidence):

```sh
python3 hpc/run_pilot.py --mode smoke --offline --output /tmp/hpc-pilot-smoke-unique
```

- `architecture/`: executable pilot P/B1–B5, Qwen adapter, frozen pilot fixtures, tests, independent scorer and plot scripts. Historical demonstration outputs are labelled offline.
- `workflow-inputs/`: all nine finalized PyPSA/PYPOWER bundles, preserved source, standard CWL interfaces, separate scientific contracts/catalogs, and each workflow's `dataset input/` files and source documentation. These are supplied for subsequent integration; the pilot never silently substitutes its fixtures for them.
- `hpc/`: preparation, Slurm submission, offline compute-job loading, runtime checks and pilot harness.
- `MANIFEST.json`: transfer integrity for every packaged file.
- `PACKAGE_VALIDATION.json`: local verification evidence and explicit limits.

This archive has been tested locally, including mocked Slurm submission and an explicitly offline matrix. **It has not been submitted to your server, and the full 27B tensor runtime has not been exercised here.** The first server job is the actual environment/inference acceptance test. No result is fabricated if that test fails.
