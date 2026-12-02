# Qwen3.8-27B integration

The default agent is now **Qwen/Qwen3.8-27B**, running locally through Transformers. No OpenAI API key or Hugging Face login is required for these public weights. The first actual agent request downloads the required official files; later runs reuse and verify the cache. Nothing silently falls back to a scripted answer or another model.

## Setup and run

Use Python 3.12 on a machine with sufficient disk and inference memory. A GPU server is recommended. The pinned BF16 checkpoint contains approximately 55.6 GB of files; allow at least 58 GB free for the model cache alone, plus dependencies, logs, and working space. Runtime memory must also hold weights, activations, and the attention cache. An 80 GB GPU is a practical starting point, not a measured minimum. CPU float32 needs substantially more memory and will be slow. This code does not provision or pay for a cloud machine.

From the package root:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[qwen]'
python -m pilot.qwen_model --cache /path/to/large-disk/qwen
python -m pilot --architecture P --agent qwen --case power_cyclic --flaw loop --repairs 2 --model-cache /path/to/large-disk/qwen
```

The check command prints capacity and exits with status 2 if the disk is too small. It downloads no weights. The experiment command downloads and verifies missing model files automatically before inference. Download in advance, if desired:

```sh
python -m pilot.qwen_model --cache /path/to/large-disk/qwen --download
```

P and B2–B5 all use the same pinned model and decoding settings. B1 directly executes without a model. B2/B3 use the no-tools adapter; P/B4/B5 use the allowlisted inspect/search/edit adapter. Choose a baseline with `--architecture B2`, etc. Memory is exclusive to P. Keep separate `--state` directories for independent experiments; a warm P cache is a distinct experimental condition.

Defaults: BF16, automatic device mapping, greedy decoding, thinking disabled, input cap 16,384 tokens, output cap 4,096 tokens, at most 8 model rounds per repair invocation, at most 100 tool calls across a run, and the existing bounded workflow repair limit. `--device`, `--dtype`, `--max-new-tokens` and `--model-cache` are configurable. Input overflow and truncated output fail rather than silently changing the task. Sampling is disabled; numerical inference is not guaranteed bit identical across hardware.

## Files and safeguards

- `pilot/models/qwen.lock.json`: official model ID, immutable source revision, required file sizes and hashes.
- `pilot/qwen_model.py`: disk check, pinned automatic download, cached-file verification, lazy model loading and bounded generation. Only safetensors weights; remote Python is disabled.
- `pilot/qwen_agent.py`: native Qwen tool-call parsing and the single-agent/no-tools adapters. No arbitrary shell, private-test access, or source-library edits.
- `pilot/__main__.py`: default model selection for P and baselines. `--agent offline` explicitly selects a test double.
- `tests/test_qwen.py`: download/cache/integrity/parser/bound tests and a mocked full repair loop.

The historical `api_usage` report field counts local generation requests/tokens/tool calls for Qwen; it does not imply API billing.

Model revision, file-manifest hash, decoding settings and installed inference-library versions are recorded in provenance and included in P's memory key. Changing them invalidates memory reuse. Existing static checks, white-box checks, independent black-box checks and execution-failure → repair → regression → static recheck → execution order remain in place.

## Verification status and scope

The adapter and orchestration tests use explicitly labelled mock generation, not actual 27B inference. The real tokenizer/template is checked separately when recorded in `evidence/qwen-integration-validation.json`. Live weights and scientific experiments have not been run here: this workstation has insufficient free disk space for the checkpoint. Full inference compatibility, memory consumption, throughput and scientific performance remain to be measured on a suitable machine.

This integration modifies the existing executable six-case pilot. It does **not** connect the separate nine finalized PyPSA/PYPOWER input bundles to an executable orchestration layer. Those bundles remain separate, and their end-to-end integration/independent workflow validation is outstanding. Do not report pilot mock tests as results for those nine workflows.

## Official sources

- Model and usage: https://huggingface.co/Qwen/Qwen3.8-27B
- Pinned configuration: https://huggingface.co/Qwen/Qwen3.8-27B/blob/37561816e66b5b9153b1b64c10968c18c1e6f4a0/config.json
- Pinned native tool template: https://huggingface.co/Qwen/Qwen3.8-27B/blob/37561816e66b5b9153b1b64c10968c18c1e6f4a0/chat_template.jinja
- Transformers: https://huggingface.co/docs/transformers/

The optional dependency versions are pinned from available releases; the complete tensor runtime has not been installed or exercised here. Record the actual hardware/software versions for every live experiment.
