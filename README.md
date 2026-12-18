# DatumPact · 数契

**Turn reviewed SQL into a data product for applications and AI agents.** DatumPact checks access and batch completeness on every query. Only a successful check lets a number through.

[简体中文](README.zh-CN.md) · [Five-minute quickstart](docs/quickstart.md) · [Download the 3-minute tour](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4) · [Apache-2.0](LICENSE)

## Can your agent safely report zero overdue projects?

At 8 AM the project snapshot is empty. Your SQL returns `COUNT(*) = 0`. Did the team finish everything on time, or has the daily upload yet to arrive?

![A verified zero disappears when the batch manifest goes missing and returns after the batch is restored](docs/media/demo.gif)

**Check the upstream manifest.** It tells you whether the snapshot was published and how many rows to expect for that department and day. DatumPact reconciles all delivered rows before counting overdue projects. The two counts can differ.

![D06 has zero expected and zero received rows. D04 has no manifest, so the count is withheld](docs/media/zero.en.svg)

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

Compare lines two and three. D06 returns `OK` with `data.overdue_count = 0`. D04 returns `NOT_READY` with no `data`. Look for `CHECK_FAILED` on D03 and `FORBIDDEN` on S009. These refusals are expected.

```sh
PYTHONPATH=src .venv/bin/python -m dpr console
```

In the Chinese UI, select D06 and click **运行查询** (Run). Select **清单缺失** (Missing manifest) and run again. Click **恢复正常** (Restore) to recheck. Stop with Ctrl+C.

## From one query to two clients

![Define the metric, reconcile the sample, review and activate, then query over REST and MCP](docs/media/workflow.en.svg)

[Video](docs/media/tour.mp4) · [English captions](docs/media/tour.en.srt) · [Chinese captions](docs/media/tour.zh-CN.srt) · [Follow along and verify both clients](docs/quickstart.md)

## Go deeper

[Commands and troubleshooting](docs/commands.md) · [SQL wizard (中文)](docs/05-M3.md) · [REST and MCP (中文)](docs/04-M2.md) · [Roadmap](docs/03-roadmap.md)

[Verification history](docs/STATUS.md) · [Contribute](CONTRIBUTING.md) · [Governance](GOVERNANCE.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
