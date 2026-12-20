# DatumPact · 数契

**One SQL metric for your app and your AI agent.**

Publish a reviewed SQL count once. Your report uses REST and your AI agent uses MCP. DatumPact checks access and reconciles each batch against an independent upstream manifest. If rows are missing, both clients get a reason to withhold the count.

**[Try the interactive demo](https://kufeng76.github.io/datumpact/playground.html?lang=en) · [Run locally](docs/quickstart.md) · [Connect an MCP client](docs/clients.md) · [简体中文](README.zh-CN.md)**

Open `docs/media/playground.html` from a checkout to replay offline, or [watch the three-minute tour](https://kufeng76.github.io/datumpact/?lang=en).

Local Alpha · source `v0.2.0a2` · The wizard supports single-table SQLite `COUNT(*)`, one day, one authorized scope and one nonnegative integer. [Read the example](#can-your-agent-safely-report-zero-overdue-projects) · [Contributing](CONTRIBUTING.md) · [Studio](docs/studio-tour.md)

## When refunds stop counting, which clients need SQL edits?

A report uses REST and an assistant uses MCP. Add the refund filter to one product. Both clients keep the same requests. Studio, REST and MCP show **3 → 2 → 3** across publication, upgrade and rollback. All four orders arrived at every step. Agree on the new meaning with consumers before release.

The store and date stay fixed for both clients. [SQL · REST · MCP](docs/version-reuse.md)

## Can your agent safely report zero overdue projects?

At 8 AM the project snapshot is empty. Your SQL returns `COUNT(*) = 0`. Did the team finish everything on time, or has the daily upload yet to arrive?

![A verified zero disappears when the batch manifest goes missing and returns after the batch is restored](docs/media/demo.gif)

**Check the upstream manifest.** It tells you whether the snapshot was published and how many rows to expect for that department and day. DatumPact reconciles all delivered rows before counting overdue projects. The two counts can differ.

Here is what the same query returns on synthetic snapshots. **D03** looks plausible at first. One project is overdue, but another row is missing. The report must wait.

| Dept | Expected | Received | Raw SQL | Decision | Reportable `overdue_count` |
|---|---:|---:|---:|---|---:|
| D01 | 5 | 5 | 2 | OK | 2 |
| D02 | 1 | 1 | 0 | OK | 0 |
| D06 | 0 | 0 | 0 | OK | 0 |
| D04 | Unknown | 0 | 0 | NOT_READY | Pending |
| D03 | 2 | 1 | 1 | CHECK_FAILED | Pending |

[SQL](examples/project-overdue/query.sql) · [Synthetic manifest](examples/project-overdue/tests/fixture.sql) · [Reproduce locally](#try-a-real-query)

## Try a real query

The commands below use the verified v0.2.0a1 wheel. On macOS or Linux with Python 3.11+ and [uv](https://docs.astral.sh/uv/), run the first command in a fresh writable directory. The second opens Studio. First use downloads dependencies. The demo uses synthetic data and needs no model, API key or Docker.

```sh
uvx --from https://github.com/kufeng76/datumpact/releases/download/v0.2.0a1/datumpact_runtime-0.2.0a1-py3-none-any.whl datumpact-runtime demo
uvx --from https://github.com/kufeng76/datumpact/releases/download/v0.2.0a1/datumpact_runtime-0.2.0a1-py3-none-any.whl datumpact-runtime console
```

[Download and checksums](https://github.com/kufeng76/datumpact/releases/tag/v0.2.0a1) · [Run from source](docs/quickstart.md) · [Trial feedback](https://github.com/kufeng76/datumpact/issues/new?template=first_run.md)

Studio uses `127.0.0.1:8787` and `var/console`. The source checkout adds an English switch. Its Integration commands use the active workspace, including a custom `--workspace`. Read the six decisions in the terminal. Only `OK` includes `data`. In the Chinese-language console, select D06, run the query, simulate a missing manifest and restore it. Watch the zero disappear and return. Press Ctrl+C to stop.

[Watch the 3-minute demo](https://kufeng76.github.io/datumpact/?lang=en) · [Wheel install and troubleshooting](docs/commands.md) · [Agent recording](https://kufeng76.github.io/datumpact/?lang=en#agent) · [Download demo](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4)

[REST](docs/clients.md#rest-decisions) · [MCP](docs/quickstart.md#clients) · [Bring your SQL](docs/sql-migration.md)

## When it fits

Try it when several clients maintain the same count and upstream can supply independent evidence. Keep an existing service for a single stable report. Missing a manifest? Start with the SQL check and effort estimate below. Joins, enterprise identity integration and public production hosting are outside this preview. [MySQL and Doris](docs/06-M4.md) are local experiments.

| Your task | Start here |
|---|---|
| Share existing business SQL | [Check SQL and DDL](docs/sql-migration.md) · [Migrate an order query](https://kufeng76.github.io/datumpact/?lang=en#migration) · [Estimate effort](https://kufeng76.github.io/datumpact/assess.html?lang=en) |
| Connect a reporting agent | [Configure MCP](docs/04-M2.md) with `mcp --demo` to distinguish zero from pending data |
| Reuse the metric in an app | [Call REST](docs/quickstart.md) and withhold totals on any non-`OK` status |

![Apps and agents share one runtime](docs/media/architecture.en.svg)

## From one query to two clients

![Review and query the same definition](docs/media/workflow.en.svg)

[Watch a local agent use MCP](https://kufeng76.github.io/datumpact/?lang=en#agent). Qwen reported zero for D06 and withheld the total because D04 was pending. This recorded run used synthetic data. Clients must still check `status`.

## Reproduce the order upgrade and rollback

[![Actual REST, MCP and console results on publication, upgrade and rollback](docs/media/versions.gif)](https://kufeng76.github.io/datumpact/?lang=en#versions)

Run from the source root. The script simulates review on synthetic data in a temporary workspace and checks nine queries across three interfaces.

```sh
uv run --locked --no-dev python tools/tour/lifecycle.py
```

[Compare SQL and repeat by hand](docs/version-reuse.md) · [Watch upgrade and rollback](https://kufeng76.github.io/datumpact/?lang=en#versions)

## Who can change the metric and who can query it?

Two receipts, one approved. A missing filter can pass all nine contract checks. An independent expected count catches it. [Watch the Studio review](https://kufeng76.github.io/datumpact/?lang=en#studio) · [Download the 90-second recording](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/studio.mp4)

[Try the receipts workflow](docs/studio-tour.md) with one `stock.receipts` product. Return a draft, resubmit it, approve it and grant read access. When the business decides to include pending receipts, compare the SQL before publishing. Replay the original request in the console, REST and MCP to see **1 → 2 → 1** across publication, upgrade and rollback. You can also try it solo as administrator. Assistance works offline. All data is synthetic.

![A reviewer comparing the definition, SQL and verification results](docs/media/studio-diff.png)

## Go deeper

[Commands and troubleshooting](docs/commands.md) · [SQL wizard (中文)](docs/05-M3.md) · [REST and MCP (中文)](docs/04-M2.md) · [Roadmap](docs/03-roadmap.md)

[Verification history](docs/STATUS.md) · [Contribute](CONTRIBUTING.md) · [Governance](GOVERNANCE.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

**Get involved**　[Choose a first task](CONTRIBUTING.md) or [report where you got stuck](https://github.com/kufeng76/datumpact/issues/new/choose). Use synthetic examples and keep credentials and business data private.

[Architecture](docs/09-Architecture.md) · [Strategy](docs/PRODUCT_STRATEGY.md) · [Team roles](docs/08-Team.md) · [Studio guide](docs/07-Studio.md) · [Code of conduct](CODE_OF_CONDUCT.md)

DatumPact Spec (DPS) describes a product. DatumPact Runtime (DPR) checks and queries it. DatumPact Studio supports authoring and review. The original `PYTHONPATH=src .venv/bin/python -m dpr demo` entry point still works.

[Apache-2.0](LICENSE) · [Good first issues](docs/first-contributions.md) · [GitHub](https://github.com/kufeng76/datumpact)
