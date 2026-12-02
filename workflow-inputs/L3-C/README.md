# L3-C: Adjust demand until AC and linear-model disagreement meets a tolerance

This folder is independently shareable. It contains exactly 3 selected function entries and their schema pairs. Additional original helper modules under upstream/ supply runtime dependencies; they are not extra workflow nodes.

- function_code.txt: verbatim selected function bodies with actual file/line locations, for inspection.
- functions.py: direct original-function loader; no copied/reimplemented algorithms.
- workflow.json: only this workflow's real functions and connections.
- schemas/cwl/: standard CWL Operation interfaces for these functions only.
- schemas/scientific/: corresponding scientific contracts only.
- catalog.json: provenance and status for these functions only.
- inputs.json and inputs/: explicitly labeled starter inputs/configuration.
- upstream/: original runtime source and licenses; no private evaluator/test suite.
- contract_check.py and check_contract.py: existing separated-contract checker, localized to this folder.
- AGENT_TASK.md: assembly/execution/repair task for the receiving agent.

## Verify and install

Run from this folder with Python 3.12:

```sh
python verify_bundle.py
python -m venv .venv
```

Activate the environment, then:

```sh
python setup_environment.py
python verify_bundle.py --import-functions --check-inputs
```

Dependency installation requires internet; source functions and starter data are included. The pinned PyPSA local-wheel packaging issue is handled by source-first imports via functions.py; import it before pypsa/pypower. PyPSA methods are unbound: pass Network as first argument. Native methods may mutate that object rather than return a network. Original return signatures in catalog.json take precedence over descriptive workflow output labels.

The actual workflow implementation and agent runner are not included. Standard CWL Operations describe interfaces only. Feedback/conversion instructions in workflow.json must become real connector code before execution. Independent scientific oracles must remain outside the agent input. This package has no model credentials.

Only original selected functions are counted. case9 is supplied as input data, not an added function node. Removing case9 and nonexistent connector nodes means some linear designs currently contain two original scientific calls; they do not yet meet the earlier three-node minimum. Do not inflate node counts or claim final benchmark readiness. Review that design point before freezing experiments.
