# Is my existing SQL worth migrating?

[Home](../README.md) · [简体中文](sql-migration.zh-CN.md) · [Estimate your effort](https://kufeng76.github.io/datumpact/assess.html?lang=en) · [Watch the 2:11 walkthrough](https://kufeng76.github.io/datumpact/?lang=en#migration) · [Captions](media/migration.en.srt)

Your daily report, admin app and AI assistant all count paid orders by store. Next month, refunds must be excluded. How many places will you have to find, edit and test the query? **If each app keeps its own copy, try one frequently revised metric.** If you already have a shared service, or a single stable report, keeping it may cost less.

![Four consumers maintain separate queries and checks or share one product via REST and MCP](media/reuse.en.svg)

## Check feasibility first

The [assessment](https://kufeng76.github.io/datumpact/assess.html?lang=en) asks about query shape, scope, batch evidence and source. You can also open `docs/media/assess.html` locally. All calculations run in the browser. No SQL or data upload is needed. Confirm compatibility with a trial in the wizard.

| What you have | What to do next |
|---|---|
| SQLite single-table `COUNT(*)`, one date, one authorized scope and one nonnegative integer result | Try the synthetic example below. Check whether your predicates work in the wizard. |
| Fixed values or uncertain access rules | Agree on the business day and who may read each store. Use two named parameters. The host controls access. |
| No independent manifest | Ask upstream for publication state and expected rows per date and scope. Counting received rows to set expectations can hide missing records. |
| JOIN, grouping, SUM, dynamic SQL or procedures | Outside this wizard. Cost any upstream preparation separately. Keep the existing service if preparation would change the meaning. |
| A live database connection | The wizard uses local SQLite. MySQL and Doris have [separate experiments](06-M4.md). The demo does not cover production deployment. |

## How much SQL changes?

Replace two constants in the [original query](../examples/wizard/orders/original.sql). The [trial query](../examples/wizard/orders/v1.sql) keeps the payment filter, table and output name.

![Replace the date and store with named parameters and retain the payment filter](media/order-sql.en.svg)

```diff
 SELECT COUNT(*) AS order_count
 FROM orders
-WHERE order_date = '2026-12-16'
-  AND store_id = 'S001'
+WHERE order_date = :order_date
+  AND store_id = :store_id
   AND status = 'PAID'
```

**Two lines change in SQL. Four roles contribute to the integration.** Track effort for each task, especially work that depends on another team.

| Who | Prepare | Verify |
|---|---|---|
| Metric owner | Business date, store, refund policy and expected result | Version 1.0.0 includes refunds. Three of four orders were paid. |
| Data engineer | [DDL](../examples/wizard/orders/schema.sql), [synthetic orders](../examples/wizard/orders/rows.csv), unique key and [independent manifest](../examples/wizard/orders/manifest.csv) | Four expected and four received. Withhold results without the manifest. |
| Platform owner | Bind grants, inspect the package, review activation and plan rollback | Only authorized scopes work. Draft changes stay private until activation. |
| Client developer | Configure consumer credentials, handle status, versions and trace IDs, test each client | Read `data` only on `OK`. Show unavailable when a batch is missing or fails reconciliation. |

## Try the wizard

Use macOS or Linux, Git, Python 3.11+ and [uv](https://docs.astral.sh/uv/). The first sync needs an index or cache. In an existing checkout, run the last two lines from the root. Use synthetic data only. Keep customer data and credentials out of the wizard.

```sh
git clone https://github.com/kufeng76/datumpact.git
cd datumpact
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr console
```

1. In a fresh workspace select **新建数据产品** (new product) → **收费站通行量** (station traffic). Borrow the template’s simulated S001–S007 grants and treat S001 as a store. Real grants require a separate host binding.
2. Enter `orders.valid_count`, `1.0.0` and “Paid orders including refunds”. Replace the query and DDL with `v1.sql` and `schema.sql` from the [orders folder](../examples/wizard/orders). Click **解析 SQL** (parse).
3. Enter `rows.csv` first, then `manifest.csv`. Changing DDL clears both. Changing rows clears the manifest. Choose **确认字段映射** (confirm mapping). The date uses DATE, the store uses TEXT and CSV headers follow DDL order. See [wizard limits](05-M3.md) in Chinese.
4. Set the unique key to `order_id`, ready state to `PUBLISHED`, date to `2026-12-16` and store to `S001`. Check **口径与依据已确认** and click **验证并试跑** (validate and try). Expect **3**. O004 is unpaid and O003 was paid then refunded.
5. Optionally export the draft. Review the query and mapping, click **审核发布**, check **已审核当前版本** and click **确认发布** (publish locally). Open **接入示例** for REST and MCP examples. Continue with [upgrade and rollback](version-reuse.md). Stop with Ctrl+C. Registered versions cannot be overwritten. Use a fresh `--workspace` path to repeat.

**Try a failure.** Leave the manifest blank at step 3 and expect `NOT_READY` on trial. Change expected rows from 4 to 3 and expect `CHECK_FAILED`. Both omit `data`. Restore 4 and rerun before publishing. Upstream must guarantee that the manifest is independent. The wizard cannot establish its origin.

## Estimate the trade-off

[Enter your own hours](https://kufeng76.github.io/datumpact/assess.html?lang=en). Count only future work. Include evidence, grants and initial review in setup. Allow time for communication and regression checks on every client. Count shared work once.

| Illustrative hours | Current | DatumPact |
|---|---:|---:|
| One-time setup | 0 | 20 |
| Connect one client | 0 | 2 |
| Shared work per change | 0 | 2 |
| Testing and edits per client per change | 3 | 0.5 |
| Annual operations | 8 | 12 |

- Initial effort = setup + clients × connection. Annual maintenance = operations + changes × (shared work + clients × per-client work).
- For four clients and six changes a year, initial effort rises from 0 to 28 hours and annual maintenance drops from 80 to 36. The first year goes from **80 to 64 hours**. With uniform savings, payback takes about 7.64 months. One additional client in year one costs 18 or 5 hours respectively.
- Change only the current per-client effort from 3 hours to 2. The first year now costs **56 vs. 64 hours**. Introducing DatumPact adds 8 hours. Check whether a shared service you already run covers your needs.

These figures are assumptions. A script’s runtime cannot predict engineering effort. Measure time by role for one real change and separately track delays and incomplete reports. The calculator assigns no price to reporting errors, infrastructure or approval delays.
