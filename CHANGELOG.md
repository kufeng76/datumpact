# Changelog

## Unreleased

## 0.1.0a3 · M4 source preview

### Added

- Add opt-in local MySQL InnoDB and Apache Doris readers behind the shared authorization, validation and deployment path.
- Exercise a read-only consistent snapshot, concurrent commit, server-side timeout, connection cleanup and single-scan event reconciliation with disposable synthetic databases.
- Add `tools/lab_m4.py`, a cumulative `tools/ci.py --m4` check and a real-pilot readiness checklist. The SQLite path has no new required dependencies.

### Review fixes

- Keep the version tab selected when a post-publish query completes. Verify navigation while that response is pending.

- Initialize both Doris privileged accounts before forwarding SQL traffic. Reject layout hints in comments, mismatched key models and reuse across scopes.
- Bound MySQL result sets, restrict count expressions and typed comparisons, and reject invalid metadata before returning any metric.

### Limits

The optional lab is for a trusted local Docker host with synthetic data. The pinned Doris BE image targets ARM64 and uses a lab-only startup configuration. No remote database access or production rollout is included.

## 0.1.0a2 · M3 source preview

### Added

- Loopback console with product search, query evidence, isolated fault scenarios, contract lineage, version controls and REST/MCP examples.
- A four-step wizard for scoped SQLite COUNT queries, declarative table definitions, CSV samples and independent batch manifests. Export draft ZIPs and explicitly review a successful trial before local activation.
- Chromium acceptance via `tools/ci.py --m3`, including file imports, failed readiness, version changes, rollback and mobile layout.

### Fixed

- Scope M2 health observations to the current binding, hide inaccessible deployments before binding checks and reject duplicate CLI keys. Existing health observations need a fresh query.
- Discard stale console results and reviews after parameter or deployment changes. Roll back staged registry changes on a failed final trial.

## 0.1.0a1 · M2 source preview

### Changed

- Enforce exact SQLite scope comparisons, plain input values and bounded request patterns. Reject implicit table reads.
- Limit directory and ZIP intake, reject links and conflicting versions, and verify artifact digests before serving.

### Added

- Local SQLite registry, trial, explicit review, activation, disable, rollback and restart verification.
- Shared REST and MCP search, description, scoped health and query operations, with separate local traces.
- Real protocol clients, concurrent promotion tests, and a disposable walkthrough in `tools/demo_m2.py`. Run `tools/ci.py --m2` for the full gate.

### Earlier local milestones

- DatumPact Runtime M0 developer preview with synthetic project and toll-station products.
- Pinned ODPS v1.1.0 and ODCS v3.2.0 schemas, 24 reference cases, and a separate runtime acceptance target.
- Contributor workflow, bilingual onboarding, CI, and cross-product verification.

- M1 local DPS draft compiler, authorization, time-bounded SQLite snapshot reads, manifest and contract checks, and redacted request traces.
- Shared trial adapter and `python -m dpr validate` / `python -m dpr demo` commands for offline use.
- CLI assertions, generated inventory regression, WAL concurrency and failure-path tests. The workflow now requires `tools/ci.py --m1`.

Version `0.1.0a1` is a source preview identifier. No stable release or production runtime is claimed.
