# DatumPact · 数契

**Share reviewed SQL across apps and AI agents. Withhold the count when data is incomplete.** Define the metric, permissions and quality checks once, then serve it over REST and MCP.

[简体中文](README.zh-CN.md) · [Five-minute quickstart](docs/quickstart.md) · [Watch demo](https://kufeng76.github.io/datumpact/?lang=en) · [Agent video](https://kufeng76.github.io/datumpact/?lang=en#agent) · [Download the 3-minute tour](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4) · [Apache-2.0](LICENSE)

**Already have SQL?** [Check compatibility](docs/sql-migration.md) · [Estimate effort and payback](https://kufeng76.github.io/datumpact/assess.html?lang=en) · [Watch the order query migration](https://kufeng76.github.io/datumpact/?lang=en#migration)

**Who checks the count?** [Watch Studio in 90 seconds](https://kufeng76.github.io/datumpact/?lang=en#studio) · [Try it in your workspace](docs/studio-tour.md) · [Download MP4](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/studio.mp4)

Two receipts, only one approved. A missing filter passes nine contract checks. See an independent reference catch it, fix the SQL without changing the client interface and hand it to a reviewer.

## Can your agent safely report zero overdue projects?

At 8 AM the project snapshot is empty. Your SQL returns `COUNT(*) = 0`. Did the team finish everything on time, or has the daily upload yet to arrive?

![A verified zero disappears when the batch manifest goes missing and returns after the batch is restored](docs/media/demo.gif)

**Check the upstream manifest.** It tells you whether the snapshot was published and how many rows to expect for that department and day. DatumPact reconciles all delivered rows before counting overdue projects. The two counts can differ.

Here is what the same query returns on synthetic snapshots. **D03** looks plausible at first. One project is overdue, but another row is missing. The report must wait.

| Dept | Expected | Received | Raw SQL | Decision | Report |
|---|---:|---:|---:|---|---:|
| D01 | 5 | 5 | 2 | OK | 2 |
| D02 | 1 | 1 | 0 | OK | 0 |
| D06 | 0 | 0 | 0 | OK | 0 |
| D04 | Unknown | 0 | 0 | NOT_READY | Pending |
| D03 | 2 | 1 | 1 | CHECK_FAILED | Pending |

[SQL](examples/project-overdue/query.sql) · [Synthetic manifest](examples/project-overdue/tests/fixture.sql) · [Reproduce locally](#try-a-real-query)

## When it fits

| If you are building… | What you can use |
|---|---|
| An AI assistant for daily reports | Call a reviewed product via MCP. A missing batch gives the agent a reason to ask the user to check back later. |
| Several apps that need the same metric | Use a versioned REST product with shared parameter, access and quality rules. |
| A handoff for a business-approved query | Check the definition and sample results in the local wizard, export a product package and review it before activation. |

![Applications use REST and agents use MCP. The same runtime checks access and reconciles the batch before reading a metric](docs/media/architecture.en.svg)

**Check the limits first.** This is the `v0.1.0a3` source preview. The wizard supports single-table SQLite `COUNT(*)` queries with one business date, one authorized scope and one nonnegative integer result. You need independent upstream evidence to establish completeness. Arbitrary SQL, joins, enterprise identity and public production hosting are outside this preview. [MySQL and Doris](docs/06-M4.md) are separate experiments.

## Try a real query

On macOS or Linux, install Git, Python 3.11+ and [uv](https://docs.astral.sh/uv/). The initial sync needs a package index or a populated cache. The synthetic demo runs locally without a model, API key, Docker or corporate database.

```sh
git clone https://github.com/kufeng76/datumpact.git
cd datumpact
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr demo
```

The terminal shows six cases. D06 has a verified zero. D04 is pending. D03 fails reconciliation. A dash means the count is unavailable. Pipes and redirection retain newline-delimited JSON. Choose explicitly with `demo --format json` or `demo --format table`. Only `OK` carries `data`.

```sh
# Reproduce the five departments above on synthetic data only
.venv/bin/python tools/tour/compare.py

# Open the local console
PYTHONPATH=src .venv/bin/python -m dpr console
```

In the Chinese UI, select D06 and click **运行查询** (Run). Select **清单缺失** (Missing manifest) and run again. Click **恢复正常** (Restore) to recheck. Stop with Ctrl+C.

Already have SQL? Select **新建数据产品 → 从已有 SQL 开始**, enter the SQL and DDL, then select **解析 SQL** for local preflight. Or choose **订单统计示例** for prefilled orders. [Check scope, manifests and effort](docs/sql-migration.md).

## From one query to two clients

![Define the metric, reconcile the sample, review and activate, then query over REST and MCP](docs/media/workflow.en.svg)

[![Play the DatumPact demos](docs/media/cover.svg)](https://kufeng76.github.io/datumpact/?lang=en)

[Verify zero](https://kufeng76.github.io/datumpact/?lang=en#zero) · [Build from SQL](https://kufeng76.github.io/datumpact/?lang=en#build) · [Call both protocols](https://kufeng76.github.io/datumpact/?lang=en#clients) · [Watch a real agent](https://kufeng76.github.io/datumpact/?lang=en#agent)

**Can the two departments report a combined zero?** A local Qwen model discovered the product, read its schema and queried both scopes over MCP. It reported zero for D06 and withheld the total because D04 was pending. This recorded run used synthetic data and instructions to respect the returned status. Client code must still check `status`.

[Download video](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4) · [English captions](docs/media/tour.en.srt) · [Chinese captions](docs/media/tour.zh-CN.srt) · [Follow along and verify both clients](docs/quickstart.md)

## When refunds stop counting, which clients need SQL edits?

A report uses REST and an assistant uses MCP. Add the refund filter to one product. Both clients keep the same requests. Fresh queries return 3, then 2, then 3 after rollback. All four orders arrived at every step. Agree on the new meaning with consumers before release.

[![Actual REST, MCP and console results on publication, upgrade and rollback](docs/media/versions.gif)](https://kufeng76.github.io/datumpact/?lang=en#versions)

Run from the source root. The script simulates review on synthetic data in a temporary workspace and checks nine queries across three interfaces.

```sh
uv run --locked --no-dev python tools/tour/lifecycle.py
```

[Compare SQL and repeat by hand](docs/version-reuse.md) · [Watch upgrade and rollback](https://kufeng76.github.io/datumpact/?lang=en#versions)

**Verify your published product.** In **接入示例** (integration), click **复制验证命令** (copy check). Keep the console running and execute in the same source root. The command includes the current product, parameters, version, output field, workspace and port. Copy again after an upgrade or rollback. This example requires [orders 1.0.0](docs/sql-migration.md) published in the default workspace.

```sh
.venv/bin/python tools/tour/query.py --product orders.valid_count --params '{"order_date":"2026-12-16","store_id":"S001"}' --version 1.0.0 --field order_count --expect 3
```

Running `query.py` alone checks only the station example `sandbox.volume`. The automated rehearsal uses a separate disposable workspace.

## Who can change the metric and who can query it?

[Try the receipts workflow](docs/studio-tour.md) with one `stock.receipts` product. Return a draft, resubmit it, approve it and grant read access. When the business decides to include pending receipts, compare the SQL before publishing. Replay the original request in the console, REST and MCP to see **1 → 2 → 1** across publication, upgrade and rollback. You can also try it solo as administrator. Assistance works offline. All data is synthetic.

![A reviewer comparing the definition, SQL and verification results](docs/media/studio-diff.png)

## Go deeper

[Commands and troubleshooting](docs/commands.md) · [SQL wizard (中文)](docs/05-M3.md) · [REST and MCP (中文)](docs/04-M2.md) · [Roadmap](docs/03-roadmap.md)

[Verification history](docs/STATUS.md) · [Contribute](CONTRIBUTING.md) · [Governance](GOVERNANCE.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

<details>
<summary>Local development preview · Studio, integrations and commands</summary>

DatumPact is an open-source service layer that delivers trusted data products from existing enterprise data systems to AI agents and business applications. See the [product strategy (Chinese)](docs/PRODUCT_STRATEGY.md). **DatumPact Spec (DPS)** defines the product package. **DatumPact Runtime (DPR)** enforces access and quality checks. **DatumPact Studio** supports authoring, review and operations.

**v0.1.0a3 · Studio source preview** · [Open the console guide](docs/05-M3.md) · [Verification record](docs/STATUS.md) · [Module guide (Chinese)](docs/09-Architecture.md)

## Choose an integration

- **Build from SQL** with `PYTHONPATH=src .venv/bin/python -m dpr console`. Follow the [receipts example](docs/07-Studio.md) to turn scoped SQLite COUNT SQL and DDL into a draft. Two rows should arrive and one should match.
- **Connect an MCP client** using the stdio configuration below. Replace both absolute paths. The demo creates a temporary identity. No token or manual setup is needed.
- **Try REST** by setting a random `DPR_TOKEN` of at least 24 ASCII characters and running `PYTHONPATH=src .venv/bin/python -m dpr serve --demo`. Send it as a Bearer token. See the [copyable curl commands](docs/04-M2.md#用-rest-复核) or [run both clients](#try-both-protocols).

```json
{
  "command": "/absolute/path/datumpact/.venv/bin/python",
  "args": ["-m", "dpr", "mcp", "--demo"],
  "env": {"PYTHONPATH": "/absolute/path/datumpact/src"}
}
```

For a client-specific example, see the [tested OpenCode configuration](docs/04-M2.md#opencode-接入实测). Switch from `--demo` to the [Studio workspace](docs/07-Studio.md#将已发布的合成产品交给客户端) to query a product you published locally. Keep the workspace consumer key out of prompts and config files.

Call `search_products` with `{"q":"project"}`, pass the returned `product` as `product_id` to `describe_product`, then call `query_product` with `{"product_id":"project.overdue_count","parameters":{"day":"2026-12-16","dept":"D06"}}`. Read `structuredContent` or parse the equivalent JSON in `content[0].text`. Expect `OK` with zero. Change D06 to D04 and expect `NOT_READY` without data. Each `--demo` process serves only the two synthetic products and cleans up its temporary host on normal exit.

## Studio source preview

Open **Studio 工作台 → 从 SQL 创建** in the console below. Turn scoped SQLite COUNT SQL and DDL into a five-file DPS draft ZIP before loading samples. Search, save, reopen, duplicate and delete local drafts. Sample rows, manifest rows and approvals are excluded from saved drafts. See the [receipts walkthrough in Chinese](docs/07-Studio.md).

Each trial runs nine isolated contract scenarios. Optionally check an independent expected count, download the test report and review suggested corrections. Inspect changes to SQL, definitions, contracts and access before approving or returning a candidate. Compare historical versions and review decisions in version management.

Open **运行监控** to inspect recorded queries, success rate, latency and quality issues by product, version and time window. Drill down by rule or trace ID, acknowledge individual events and read the latest health observation for an authorized scope. See the [local monitoring walkthrough in Chinese](docs/07-Studio.md#m63--运行监控与质量运营).

Administrators can issue, rotate and revoke individual console keys under **成员与权限**. Developers submit tested candidates, reviewers return or approve them, operators manage deployments and quality events, and consumers query one assigned product and scope. See the [local role walkthrough in Chinese](docs/08-Team.md).

**自然语言辅助** defaults to offline rules. For optional local inference, use a trusted Ollama instance with a fully local, installed model. After syncing dependencies, substitute your model name below. Use synthetic requirements and schema only. Review suggestions before applying them. Activation still requires independent evidence, a successful trial and explicit review.

```sh
DPR_OLLAMA_MODEL=qwen3.8:27b PYTHONPATH=src .venv/bin/python -m dpr console
```

## Try the local console

From the source root on macOS or Linux with Python 3.11+, uv and a browser, run

```sh
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr console
```

The Chinese-language console opens on 127.0.0.1:8787. Choose a synthetic project or toll-station product. Simulate a late batch or missing manifest, inspect the checks, then restore the original result. Select **新建数据产品** to try the four-step wizard. It accepts a scoped SQLite COUNT query, a table definition, sample CSV and a separate batch manifest. Export a draft ZIP or review and activate it locally. A missing manifest blocks publication.

![Local query and checks](docs/images/console.png)

Use `console --no-open --port 0 --workspace var/console` for manual access. Open the printed URL and enter the contents of the indicated key file locally. The admin key rotates on restart. Keep it and the separate consumer token private. This workspace is independent of the M2 host. Press Ctrl+C to stop. Save needed drafts before removing only the generated workspace and project virtual environment.

For M1–M3, Studio and offline assistant verification, install the development dependencies and Chromium first. An initial download may be required.

```sh
uv sync --locked
uv run --locked playwright install chromium --only-shell
uv run --offline --locked python tools/ci.py --m3
```

Run the optional local-model browser test with `DPR_OLLAMA_MODEL=qwen3.8:27b uv run --offline --locked python tools/browser_m3.py --with-model`.

## M4 · Optional local database lab

This preview adds reproducible integration checks for MySQL 8.0.45 InnoDB and Apache Doris 2.1.9. Use the [lab and pilot checklist](docs/06-M4.md) on a trusted local Docker host. The scripts create temporary synthetic databases and randomly generated reader credentials. SQL ports bind only to loopback. First use can download large images. The default console and SQLite engine remain independent of Docker and PyMySQL.

The database lab was verified on Apple Silicon with a local Docker engine. Its Doris BE image is pinned to ARM64. The disposable lab uses a reduced startup check for memory mappings. Review the [host settings and restrictions](docs/06-M4.md) before running it. Never supply customer data or credentials.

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

Use `PYTHONPATH=src uv run --locked python -m dpr --help` for options. The default host is `var/dpr`. Set `--home PATH` before the command to use another local directory. See [the walkthrough and protocol table](docs/04-M2.md).

| Command | Purpose |
|---|---|
| `init-demo` | Provision an unused local directory with synthetic sources. Set DPR_TOKEN to a random token of at least 24 ASCII characters first. |
| `validate PATH`, `import PATH`, `list` | Check or register a directory or ZIP, then list immutable versions and their digests. |
| `trial SHA --params JSON`, `approve SHA`, `activate SHA` | Run the exact artifact with host grants, then record local review and switch the deployed version. Only active product and contract documents are eligible. |
| `disable NAME`, `rollback NAME` | Stop serving a product or restore a previously reviewed version. |
| `serve --port 8765`, `mcp` | Serve REST on 127.0.0.1 with bearer authentication, or use MCP stdio with DPR_TOKEN inherited from the host. |
| `trace TRACE_ID` | Inspect a query decision without storing raw rows or result values. |

Keep host settings and credentials private. The preview assumes a trusted local administrator, authorized local members and reviewed SQL. Approval is local. There is no enterprise identity provider, network-facing deployment or production connector.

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
| [Projects](examples/project-overdue/tests/cases.yaml) · D01 / D06 | 2 overdue projects / confirmed zero |
| D04 / D03 | `NOT_READY` / `CHECK_FAILED`, no number |
| [Traffic](examples/station-volume/tests/cases.yaml) · S001 / S009 | 3 passages / `FORBIDDEN`, no number |

The six-scenario demo prints one JSON object per line. Expected denials and missing batches are part of the walkthrough. A single request exits 0 for `OK`, 1 for a business or source error. Invalid CLI usage or an invalid package exits 2. Use `stage`, `rule` and `trace_id` to diagnose failures. Check the upstream manifest for D04 and compare its expected count with delivered rows for D03. Only `OK` includes `data`.

## Verify or contribute

The strict gate checks `TARGET trusted reference only` and `TARGET src/dpr` separately (24/24 and six standard documents each), tests a generated inventory product (3/3), and exercises the CLI and SQLite WAL. See [local evidence and limitations](docs/STATUS.md), [task index](docs/issues.md) and [M1 criteria](docs/02-M1.md).

The SQL profile supports one fact table and one independent manifest with shared date and scope keys, scoped scalar checks, count reconciliation and one nonnegative integer output. Unsupported query forms fail validation. Keep host connections exclusive and idle during a request. Use only trusted packages. This preview provides no sandbox for untrusted imports.

- **Repository and package** · The repository is `datumpact`. The Python distribution and MCP server ID remain `datumpact-runtime`. Use `PYTHONPATH=src` and `python -m dpr` from the repository root.
- **DPS** is this project's execution profile. It binds [ODPS and ODCS](THIRD_PARTY_NOTICES.md) to local SQL and policy. It does not imply full implementation of either standard.
- **Product packages** describe business rules. Keep company extensions and data outside this repository.

[Governance](GOVERNANCE.md) · [Conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Apache-2.0](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)

</details>
