# LicenseGraph

LicenseGraph is a GenLayer Intelligent Contract for dependency-aware software license compatibility and obligation evaluation. It records packages, HTTPS license-evidence URLs, package relationships, and evaluation state, then asks GenLayer validators to interpret the evidence against a project distribution policy.

The contract source in [`contract.py`](contract.py) is the actual source supplied for the existing deployed contract. This repository does not redeploy or modify that contract.

## Purpose

License obligations can change across a dependency graph: one package may carry notice requirements, while another package or its dependencies may impose incompatible redistribution, copyleft, attribution, patent, or linking terms. LicenseGraph evaluates a package with a snapshot of the compatibility decisions of its direct dependencies, rather than treating a package in isolation.

The graph therefore matters because:

- an upstream package can inherit unresolved or incompatible license decisions from dependencies;
- evidence changes must invalidate dependent evaluations;
- adding or removing relationships must invalidate affected evaluations;
- package removal must make downstream evaluations stop trusting removed dependencies;
- policy changes must force package re-evaluation.

## Deployment

| Field | Value |
|---|---|
| Contract name | `LicenseGraph` |
| Contract address | `0xf9417FFA9649c9F443D3b50E9F83743eB5158D42` |
| Deployment transaction | `0x8da1beb6b63d5b18e67600d543964372c7cbf891df8ef83680b356b1fa1460d0` |
| Deployment status | `FINALIZED` |
| Constructor project name | `LicenseGraph` |
| Distribution policy | `We distribute our application as proprietary software. We do not publish our source code.` |

The address and deployment transaction should be used only for the already-deployed instance described above. The repository does not contain a redeployment instruction or an instruction to change the contract.

**Verification status:** the deployment status and verified Studio observations are supplied by the submission author. Transaction history beyond the deployment transaction and the confirmed React/Next.js Studio observations was not independently available in this repository.

## Verified on-chain evidence

The following observations were verified in GenLayer Studio:

| Package | License | Decision | Revision | Stale |
|---|---|---|---|---|
| `react` | MIT | `COMPATIBLE` | 1 | `false` |
| `nextjs` | MIT | `COMPATIBLE` | 2 | `false` |

The dependency relationship `nextjs -> react` was active. Next.js was re-evaluated after React was registered as a dependency, and the final Next.js evaluation recognized React's compatible status. The Next.js evaluation demonstrated validator disagreement followed by a successful leader appeal and accepted consensus.

No additional transaction hashes are invented or claimed by this repository.

## Contract behavior

### Package records

`add_package(package_id, package_name, license_url)` requires the owner, a valid package ID, a package name, an HTTPS evidence URL, package capacity, and a unique package ID. A new package starts as `PENDING`, with empty obligations, a stale flag of `true`, revision `0`, and the explanation `Awaiting license evaluation`.

Package IDs are 1–48 characters and may contain ASCII letters, digits, `-`, `_`, and `.`.

### Relationships

`add_dependency(package_id, dependency_id)` creates a directed package-to-dependency edge, unless a cycle would result or the relationship already exists. It marks the package and upstream dependents stale.

`remove_dependency(package_id, dependency_id)` deactivates an active relationship and marks the package and upstream dependents stale.

The graph supports at most 100 packages and 300 relationship records. Removed packages and relationship records remain represented in state where applicable, but are marked inactive or removed rather than deleted.

### License evidence

`update_license(package_id, new_license_url)` updates an active package's HTTPS evidence URL, sets its decision to `PENDING`, marks it stale, and marks upstream dependents stale. Evidence URLs are limited to 500 characters.

License evidence returned by `gl.nondet.web.get()` is bounded by `MAX_LICENSE_LENGTH = 20000` characters. Empty evidence and an HTTP 404 body receive `REVIEW` without invoking the general prompt. Evidence longer than the limit also receives `REVIEW`.

### Policy updates

`update_policy(new_policy)` requires the owner and a non-empty policy. It replaces the project distribution policy and marks every active package `PENDING` and stale. As in the source, it does not call `_mark_dependents_stale()` directly; however, direct dependency evaluation gates check the stale state of dependencies, so upstream evaluations should be re-evaluated and will receive `REVIEW` if a dependency is stale.

### Evaluation lifecycle

`evaluate_package(package_id)` captures the package license URL and a snapshot of direct dependencies before making the non-deterministic assessment:

- decision
- stale flag
- obligations
- direct dependency decision

The snapshot is sent to validators along with the package name, distribution policy, and license evidence. The source treats evidence inside an explicit `<license_evidence>` block as untrusted and instructs the validator not to follow instructions contained in it.

The assessment is allowed to return only:

- `COMPATIBLE`
- `INCOMPATIBLE`
- `REVIEW`

The leader and validators use a comparative prompt consensus principle. After consensus, the contract applies a deterministic dependency gate:

- a stale dependency makes the package `REVIEW`;
- a `PENDING`, `REMOVED`, or otherwise non-compatible dependency makes the package `REVIEW`;
- an incompatible dependency makes the package `INCOMPATIBLE`.

The evaluation revision increments by one after a consensus result is accepted and stored.

### Stale state

A stale evaluation is not assumed valid. Staleness is introduced by:

- initial package registration;
- license evidence updates;
- adding or removing relationships;
- policy updates;
- removal of a package or its upstream dependency relationships.

`update_license()`, `add_dependency()`, `remove_dependency()`, and `remove_package()` propagate stale state upstream through active dependency edges. Re-evaluating a package sets `stale` to `false` for that package only after consensus and deterministic dependency checks.

## Deterministic logic versus validator interpretation

The contract mixes two kinds of behavior:

### Deterministic logic

On-chain Python logic validates IDs and URLs, enforces the owner, enforces limits, detects cycles, snapshots dependency state, marks stale evaluations, and applies hard dependency gates after consensus. This logic does not infer the meaning of a license.

### Validator-based interpretation

`gl.nondet.web.get()` retrieves evidence and `gl.nondet.exec_prompt()` asks validators to interpret the license terms. Comparative prompt consensus decides the returned structure. The prompt can identify obligations and explanations, but validator interpretation and accepted consensus determine the non-deterministic result.

This means a license result is evidence-dependent and consensus-based; it is not a local lookup or a guarantee of legal advice.

## Public methods

| Method | Access | Purpose |
|---|---|---|
| `get_package(package_id)` | view | Return one package's serialized state |
| `get_project_state()` | view | Return project policy, package records, and relationships |
| `add_dependency(package_id, dependency_id)` | write, owner | Add an active dependency relationship |
| `add_package(package_id, package_name, license_url)` | write, owner | Register a package and initial evidence |
| `evaluate_package(package_id)` | write | Evaluate license evidence and dependency decisions |
| `remove_dependency(package_id, dependency_id)` | write, owner | Deactivate a relationship |
| `remove_package(package_id)` | write, owner | Deactivate a package and its incident edges |
| `update_license(package_id, new_license_url)` | write, owner | Replace evidence for an active package |
| `update_policy(new_policy)` | write, owner | Replace the distribution policy |

## How to interact

Use a GenLayer-compatible client or Studio interface to call the methods above on `0xf9417FFA9649c9F443D3b50E9F83743eB5158D42`. View methods return JSON strings. Package IDs must follow the validation rules described above, and license evidence URLs must use HTTPS.

Typical lifecycle:

1. Add a package with license evidence.
2. Register dependencies as needed.
3. Evaluate dependencies before upstream packages.
4. Evaluate the upstream package.
5. Re-evaluate after license evidence, policy, or dependency changes.

The contract itself may be invoked directly through the GenLayer tooling used to submit or inspect this contract; repository setup does not include generated SDK bindings or a frontend.

## Repository contents

- [`contract.py`](contract.py) — supplied deployed source
- [`docs/architecture.md`](docs/architecture.md) — implementation-focused state and evaluation notes
- [`tests/test_contract_source.py`](tests/test_contract_source.py) — static source checks
- [`LICENSE`](LICENSE) — repository licensing status

## License

The deployed contract's distribution policy is proprietary. This repository's public source availability does not itself grant a redistribution or modification license. The repository license file is intentionally explicit about that status. It must not be interpreted as evidence that the deployed contract's own legal license terms are MIT or that the contract is an open-source license notice.

