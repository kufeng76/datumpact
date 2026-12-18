# DatumPact · 数契

**Share reviewed SQL across apps and AI agents. Withhold the count when data is incomplete.** Define the metric, permissions and quality checks once, then serve it over REST and MCP.

[简体中文](README.zh-CN.md) · [Five-minute quickstart](docs/quickstart.md) · [Watch demo](https://kufeng76.github.io/datumpact/?lang=en) · [Agent video](https://kufeng76.github.io/datumpact/?lang=en#agent) · [Download the 3-minute tour](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4) · [Apache-2.0](LICENSE)

**Already have SQL?** [Check compatibility](docs/sql-migration.md) · [Estimate effort and payback](https://kufeng76.github.io/datumpact/assess.html?lang=en) · [Watch the order query migration](https://kufeng76.github.io/datumpact/?lang=en#migration)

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

## Go deeper

[Commands and troubleshooting](docs/commands.md) · [SQL wizard (中文)](docs/05-M3.md) · [REST and MCP (中文)](docs/04-M2.md) · [Roadmap](docs/03-roadmap.md)

[Verification history](docs/STATUS.md) · [Contribute](CONTRIBUTING.md) · [Governance](GOVERNANCE.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
