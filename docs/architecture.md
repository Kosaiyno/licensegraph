# LicenseGraph architecture

## State model

The contract stores package and relationship identity in dynamic arrays and detailed fields in `TreeMap` values:

- package names and license URLs;
- active package and relationship flags;
- decisions and obligations;
- explanations;
- stale flags;
- evaluation revisions.

The project state and package views serialize the state to JSON strings.

The relationship key is `"{package_id}>{dependency_id}"`. Relationship records remain addressable after removal because the relationship activity map records `false` instead of deleting the edge.

## Evaluation snapshot

Before non-deterministic assessment, `evaluate_package()` gathers all active outgoing edges for the package. Each dependency entry contains:

- ID;
- package name;
- latest decision;
- stale flag;
- obligations JSON string.

The snapshot is JSON-serialized with sorted keys, then included in the validator prompt and used in the post-consensus dependency gate.

## Consensus and deterministic gates

The nondeterministic phase has two safeguards:

1. Prompt output is structurally validated.
2. A deterministic dependency gate overwrites or forces the final decision after consensus.

The consensus result is validated for allowed decision values, obligation-array shape, and explanation type before state is written.

## Stale propagation

License and relationship updates mark a changed package stale and call `_mark_dependents_stale()`. `_mark_dependents_stale()` follows incoming edges upward and marks each active upstream parent stale.

Removing a package follows the same propagation before incident edges are deactivated. The removed package itself is marked `REMOVED` and no longer stale.

`update_policy()` marks every active package `PENDING` and stale. It does not call `_mark_dependents_stale()` directly, but direct dependencies exposed in evaluation snapshots are stale and the deterministic gates force unresolved outcomes.

## Not implemented

The source does not include a package search index, package removal restoration, transitive license aggregation into obligations, or automatic evaluation after a dependency change. A stale package requires `evaluate_package(package_id)` to be called.
