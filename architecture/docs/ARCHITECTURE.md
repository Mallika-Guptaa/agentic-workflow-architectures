# Execution and trust boundaries

```mermaid
flowchart TD
    I[Existing workflow + schemas + specification] --> S[Test 1: static analysis]
    S --> A[Single OpenAI agent]
    A <--> T[Search / inspect / edit tools]
    A <--> M[Version-aware validated artifact memory]
    A --> E[Execute: Test 2 white-box + Test 3 black-box]
    E -->|pass| O[Validated artifact + evidence]
    O --> M
    E -->|failure, retries remain| A2[Same agent repairs]
    A2 --> R[Test 4: regression]
    R --> S2[Static recheck]
    S2 -->|both pass| E
    S2 -->|check fails, retries remain| A2
    E -->|bound exhausted| F[Failure report]
    S2 -->|bound exhausted| F
```

There is no separate controller node. `engine.run()` is the small orchestration function. The first static report always reaches the agent. Before executing an edited candidate, the interpreter's admission checks run again; a failed initial admission terminates as a candidate rejection and does not trigger regression. After an actual execution failure, each repair consumes one retry, then regression is recorded, then Test 1 is recorded again, and execution is retried only when both pass. Regression's own safe interpreter performs admission checks internally; that does not reorder the visible research stages.

**Inputs:** a Python source artifact, registered function schemas, and an immutable per-run specification describing domain, structure, allowed calls, termination bound, input/output contracts and physical task. Unknown functions or shapes require explicit registration, individual tests and a new independent evaluator. The six examples have fixed 2- or 3-element arrays; unsupported schemas fail closed.

**Agent:** one Responses API client, repeatedly invoked for bounded repair. Search/inspect operate on an explicit snapshot of public function/adaptor/schema files. Edit stages only candidate source and connector JSON in memory. No shell, arbitrary path, package installation, evaluator read, schema edit or original-function write tool exists. The agent's returned objects and context are copied at the boundary.

**Connectors:** affine unit conversions in a tiny representation. Source and target units determine shape/meaning and the converter node substituted. Arbitrary semantic conversions (e.g. temperature to electrical load) are refused. Candidate coefficients may be wrong; Test 3 detects that. This deliberately small connector family can be extended with independently tested reorder, reshape and field-mapping primitives later.

**White-box:** contracts are checked around every registered function call. Trace contains public argument values and intermediate outputs. Loops must terminate through a predicate, not merely exhaust their iteration budget. Partial traces survive execution failure. Instrumentation covers trusted wrapper boundaries, not every internal line in third-party libraries.

**Black-box:** `evaluator.reference()` is written separately from `science.py`, the candidate and the scientific-library wrappers. Power uses a closed-form nodal matrix solution; temperature uses direct statistics/closed-form cooling. Tolerances are fixed at 1e-10. No expected result is given to the repair agent. These oracles cover only this small benchmark domain.

**Regression:** evaluator-owned alternate inputs plus the failing public input are rerun after repair. The agent receives only regression pass/fail, never private inputs or expected outputs. Existing contracts, required nodes and independent numerical reference are rechecked. The application unit test suite is distinct from Test 4 and can be run by the developer at any time.

**Memory:** SQLite keyed by hashes of implementation/evaluator code, all installed distribution versions for scientific mode, schema registry, Python version, full spec and input values. Candidates also carry their own hashes. Retrieval is exact-context reuse, not semantic/vector retrieval across unrelated workflows. The whole workflow and its connector artifacts are persisted together. Both Test 1 and execution Tests 2/3 must pass again before reuse is suggested. Test 4 is not used for routine retrieval.

**Evidence:** every run has a unique identifier and JSON event history, candidate snapshots, provenance and metrics. No raw OpenAI HTTP error or response object is logged. Failures are sanitized. Local hashes are reproducibility aids; filesystem administrators can alter both data and hashes. Scientific functions are immutable through the exposed tools, with before/after source hashes checked before accepting a run.

Model implementation: the single agent now defaults to pinned local Qwen3.8-27B. [Qwen setup](QWEN.md) documents automatic download, integrity checks, tool boundaries, limits, and outstanding nine-workflow integration. The architecture test order is unchanged.
