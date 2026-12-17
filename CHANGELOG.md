# Changelog

## Unreleased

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

The repository version `0.1.0a1` is a source preview identifier. No stable release or production runtime is claimed.
