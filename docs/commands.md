# Local commands and verification

[DatumPact](../README.md)

## Run a downloaded wheel

Use the v0.2.0a2 wheel from [GitHub Releases](https://github.com/kufeng76/datumpact/releases/tag/v0.2.0a2) or build it with `uv build --wheel` in a clean checkout and copy it from `dist/`. Start in a fresh writable folder on macOS or Linux with Python 3.11+ and uv. Dependencies download on first use.

```sh
uvx --from ./datumpact_runtime-0.2.0a2-py3-none-any.whl datumpact-runtime demo
uvx --from ./datumpact_runtime-0.2.0a2-py3-none-any.whl datumpact-runtime console
```

Query D06 in the console and simulate a missing manifest. Press Ctrl+C to exit. The workspace lives in `var/console` under the launch directory. Save your drafts before removing it. Run the verification command from **Integration** in that same directory. Commands below that use `tools/` require the full source checkout.

For a reusable environment install the file locally. Wheel dependencies follow version ranges. Use the source checkout and `uv.lock` for locked versions. This preview has no PyPI release.

```sh
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python ./datumpact_runtime-0.2.0a2-py3-none-any.whl
.venv/bin/datumpact-runtime demo
```

## Try the local console

From the source root on macOS or Linux with Python 3.11+, uv and a browser, run

```sh
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr console
```

Studio opens on 127.0.0.1:8787. Select **English** on the sign-in page or in the header. Choose a synthetic project or toll-station product. Simulate a late batch or missing manifest, inspect the checks, then restore the original result. Select **New product** to try the four-step wizard. It accepts a scoped SQLite COUNT query, a table definition, sample CSV and a separate batch manifest. Export a draft ZIP or review and activate it locally. A missing manifest blocks publication.

![Local query and checks](images/console.png)

Use `console --no-open --port 0 --workspace var/console` for manual access. Open the printed URL and enter the contents of the indicated key file locally. The admin key rotates on restart. Keep it and the separate consumer token private. This workspace is independent of the M2 host. Press Ctrl+C to stop. Save needed drafts before removing only the generated workspace and project virtual environment.

For complete M1–M3 verification, install the development dependencies and Chromium first. An initial download may be required.

```sh
uv sync --locked
uv run --locked playwright install chromium --only-shell
uv run --offline --locked python tools/ci.py --m3
```

## M4 · Optional local database lab

This preview adds reproducible integration checks for MySQL 8.0.45 InnoDB and Apache Doris 2.1.9. Use the [lab and pilot checklist](06-M4.md) on a trusted local Docker host. The scripts create temporary synthetic databases and randomly generated reader credentials. SQL ports bind only to loopback. First use can download large images. The default console and SQLite engine remain independent of Docker and PyMySQL.

The database lab was verified on Apple Silicon with a local Docker engine. Its Doris BE image is pinned to ARM64. The disposable lab uses a reduced startup check for memory mappings. Review the [host settings and restrictions](06-M4.md) before running it. Never supply customer data or credentials.

```sh
uv sync --locked --extra lab
uv run --offline --locked --extra lab python tools/lab_m4.py mysql
uv run --offline --locked --extra lab python tools/lab_m4.py doris
uv run --locked --extra lab playwright install chromium --only-shell
uv run --offline --locked --extra lab python tools/ci.py --m4
```

The full gate runs M1–M3 first. M4 tests a concurrent commit during an InnoDB read, server cancellation, session cleanup and single-statement event counts in Doris. The Doris profile requires a single duplicate-preserving table containing both events and independent manifests. Customer environments and production deployment remain outside this lab.

## Try both protocols

Run from the repository root on macOS or Linux with Python 3.11+ and uv. The first sync needs a package index or a populated cache.

```sh
uv sync --locked
uv run --offline --locked python tools/demo_m2.py
uv run --offline --locked python tools/ci.py --m2
```

The walkthrough creates a temporary local host and random credential, imports the two synthetic candidates, simulates review, then compares six decisions using real HTTP and MCP clients. It shuts down and removes the temporary host. Look for `PASS M2 REST + MCP 6/6`. No model, customer network, container or external account is needed.

### Local administration

Use `PYTHONPATH=src uv run --locked python -m dpr --help` for options. The default host is `var/dpr`. Set `--home PATH` before the command to use another local directory. See [the walkthrough and protocol table](04-M2.md).

| Command | Purpose |
|---|---|
| `init-demo` | Provision an unused local directory with synthetic sources. Set DPR_TOKEN to a random token of at least 24 ASCII characters first. |
| `validate PATH`, `import PATH`, `list` | Check or register a directory or ZIP, then list immutable versions and their digests. |
| `trial SHA --params JSON`, `approve SHA`, `activate SHA` | Run the exact artifact with host grants, then record local review and switch the deployed version. Only active product and contract documents are eligible. |
| `disable NAME`, `rollback NAME` | Stop serving a product or restore a previously reviewed version. |
| `serve --port 8765`, `mcp` | Serve REST on 127.0.0.1 with bearer authentication, or use MCP stdio with DPR_TOKEN inherited from the host. |
| `trace TRACE_ID` | Inspect a query decision without storing raw rows or result values. |

Keep host settings and credentials private. The preview assumes a trusted local administrator and reviewed SQL. Approval is local. There is no enterprise identity provider, network-facing deployment or production connector.

## Validate drafts and run the original CLI demo

Use Python 3.11+ and uv. The initial sync needs a package index or a populated cache. After sync, add `--offline` after `uv run` to work offline. No credentials, Docker, model or customer data required.

```sh
uv sync --locked
PYTHONPATH=src uv run --locked python -m dpr validate examples/project-overdue
PYTHONPATH=src uv run --locked python -m dpr validate examples/station-volume
PYTHONPATH=src uv run --locked python -m dpr demo
PYTHONPATH=src uv run --locked python -m dpr demo project.overdue_count --params '{"day":"2026-12-16","dept":"D01"}'
PYTHONPATH=src uv run --locked python -m dpr demo traffic.station_daily_volume --params '{"pass_date":"2026-12-16","station_id":"S001"}'
uv run --locked python tools/ci.py --m1
```

`validate` checks a trusted directory against the local ODPS and ODCS schemas and compiles its binding without running fixtures. `demo` uses only the two bundled, digest-checked fixtures in isolated in-memory databases. The host sets the grants and fixes the Shanghai date to 2026-12-17.

| Scenario | Expected decision |
| --- | --- |
| [Projects](../examples/project-overdue/tests/cases.yaml) · D01 / D06 | 2 overdue projects / confirmed zero |
| D04 / D03 | `NOT_READY` / `CHECK_FAILED`, no number |
| [Traffic](../examples/station-volume/tests/cases.yaml) · S001 / S009 | 3 passages / `FORBIDDEN`, no number |

The six-scenario demo shows a table in interactive terminals and newline-delimited JSON for pipes and redirection. Use `demo --format table` or `demo --format json` to override. Run `.venv/bin/python tools/tour/compare.py` to compare raw and verified counts for five departments. Expected denials and missing batches are part of the walkthrough. A single request exits 0 for `OK`, 1 for a business or source error. Invalid CLI usage or an invalid package exits 2. Use `stage`, `rule` and `trace_id` to diagnose failures. Check the upstream manifest for D04 and compare its expected count with delivered rows for D03. Only `OK` includes `data`.

## Verify or contribute

The strict gate checks `TARGET trusted reference only` and `TARGET src/dpr` separately (24/24 and six standard documents each), tests a generated inventory product (3/3), and exercises the CLI and SQLite WAL. See [local evidence and limitations](STATUS.md), [task index](issues.md) and [M1 criteria](02-M1.md).

The SQL profile supports one fact table and one independent manifest with shared date and scope keys, scoped scalar checks, count reconciliation and one nonnegative integer output. Unsupported query forms fail validation. Keep host connections exclusive and idle during a request. Use only trusted packages. This preview provides no sandbox for untrusted imports.

- **DPR** is DatumPact Runtime. The repository is `datumpact` and the Python import is `dpr`. During development use `PYTHONPATH=src`.
- **DPS** is this project's execution profile. It binds [ODPS and ODCS](../THIRD_PARTY_NOTICES.md) to local SQL and policy. It does not imply full implementation of either standard.
- **Product packages** describe business rules. Keep company extensions and data outside this repository.

[Governance](../GOVERNANCE.md) · [Conduct](../CODE_OF_CONDUCT.md) · [Security](../SECURITY.md) · [Changelog](../CHANGELOG.md) · [Apache-2.0](../LICENSE) · [Third-party notices](../THIRD_PARTY_NOTICES.md)
