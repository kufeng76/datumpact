# Changelog

## Unreleased

## 0.2.0a2 · Bilingual Studio and verified client examples

- Keep copied commands on the active Studio workspace. Withhold malformed query results and reject MCP tool errors in the two-client verifier.
- Limit source package inputs and compare the archive with the tracked tree in CI.
- Replay synthetic batch decisions in English and Chinese. Compare SQL, delivery evidence and the report a client can write.
- Choose English in Studio without losing the draft. Get specific preflight guidance for JOIN, GROUP BY and SUM. No new SQL shapes or authorization modes.
- Try [standalone REST and MCP clients](docs/clients.md), local Agent settings and the [English trial](docs/10-First-Trial.en.md). Use absolute links in the wheel description.

- **Upgrade and rollback.** Stop running processes and back up the entire workspace, including keys and databases. Start with a fresh directory. To revert, use the 0.2.0a1 wheel with its untouched backup.
- **Scope.** Local Alpha for macOS and Linux with Python 3.11+. DPS stays at `dps/v0.1`. SQL authoring still needs an independent manifest and supports a single-table SQLite count. GitHub prerelease only.

## 0.2.0a1 · Studio and installable Runtime preview

- Install a GitHub Release wheel or run it with `uvx --from`. The `datumpact-runtime` command shares its implementation with `python -m dpr`. Package Studio assets, fixed standards, licenses and the required synthetic examples. Reject altered standards.
- Check a deployed product over both REST and MCP from the installed Studio without a source checkout. Retain the original source script and invocation.
- Add a bilingual tour, SQL adoption and version walkthroughs, [first contributions](docs/first-contributions.md) and a first-run issue template.
- **Upgrade**. Stop all processes first. Keep a private backup of the whole workspace, including keys and databases. Use a fresh workspace for evaluation. For rollback, run the previous source release against its untouched backup. Do not open a migrated workspace with an older binary.
- **Scope**. Alpha for trusted local use on macOS and Linux. Single-table SQLite COUNT authoring still needs independent evidence. MySQL and Doris remain separate experiments. DPS stays at `dps/v0.1`. No PyPI package or public hosting support.


- Use the same SQL defaults and manifest diagnostics in Studio and the wizard. Preserve parameter and output names during assisted repairs. Show contract tests, business references and sample results separately.
- Add review notes, reopen the author’s returned draft and retry stale queries on the active version. Follow the [Studio walkthrough](docs/studio-tour.md) in English or [Chinese](docs/studio-tour.zh-CN.md).
- Suggest missing product fields on the direct SQL path, and show the identifier and purpose before sample entry. Clarify MCP search, readiness and retry behavior for agents. Include a tested OpenCode walkthrough.
- Add isolated `mcp --demo` and `serve --demo` hosts for the two synthetic products. MCP tools now return structured JSON alongside the existing text response.
- Separate contracts, connectors, runtime, authoring, assistant, Studio, API and CLI modules. Keep existing commands and legacy Python imports. Share one read session interface for execution and source probes.
- Rename the project and repository to [DatumPact](https://github.com/kufeng76/datumpact) (数契). The execution engine remains DatumPact Runtime. The Python distribution, MCP server ID and `python -m dpr` command are unchanged.
- Add individual local console keys, four roles, private drafts, a review queue, scoped consumer queries and attribution for release and quality actions.
- Add a local runtime monitor for redacted query trends, success rate, latency, scoped health and per-trace quality acknowledgements.
- Run nine generated scenarios and an optional independent metric check for Studio trials. Export a redacted report and explicitly review parameter or SQL fixes.
- Compare candidates and historical versions, return for changes, require acknowledgement of interface changes and record approval atomically with activation.
- Generate and download checked DPS drafts from scoped COUNT SQL and DDL, with explicit resolution of ambiguous record keys.
- Add a local Studio directory and private, revision-checked draft editing without sample rows or trial approvals.
- Add deterministic Chinese prompts and an opt-in loopback Ollama provider. Review structured suggestions before applying. Extend Chromium acceptance with Studio and an optional real-model path.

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
