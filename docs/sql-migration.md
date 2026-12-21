# Is my existing SQL worth migrating?

[Try the station template](quickstart.md#optional-a--turn-sql-into-a-product) with SQL, DDL, rows, a separate manifest and an independent reference. JOIN requires reviewed upstream preparation. GROUP BY produces groups outside this single-count contract. SUM changes the unit and cannot be replaced by a count. Without a manifest, stop after SQL preflight or use the synthetic template.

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

**Choose a route.** Switch Studio to **English** if needed. For prefilled orders choose **New product → Orders** and click **Parse SQL**, then continue at step 3. To start with your own query, follow these steps.

1. Choose **New product → Use existing SQL**. Keep grants S001–S007 and version 1.0.0. Leave the ID and definition blank. Enter the [query](../examples/wizard/orders/v1.sql) and [DDL](../examples/wizard/orders/schema.sql). Select **Parse SQL**. This uses the runtime scope and read-only checks against empty declarations. No rows, credentials or database connection required. Try replacing `status` with `UPPER(status)` and look for the unsupported function and line number. Restore the original query. For mixed-case values agree on upstream normalization and check the meaning first.
2. Both SQL entry points suggest `sandbox.order_count`. Set them to `orders.valid_count` and “Paid orders including refunds”. Use a date before 2026-12-17 in Shanghai. Preflight checks only the SQL and table definition.
3. Enter [rows.csv](../examples/wizard/orders/rows.csv) first, then [manifest.csv](../examples/wizard/orders/manifest.csv). Changing DDL clears both. Changing rows clears the manifest. Choose **Confirm mapping**. The date uses DATE, the store uses TEXT and CSV headers follow DDL order. See [wizard limits](05-M3.md) in Chinese.
4. Set the unique key to `order_id`, check the manifest line and change the custom default `READY` to this upstream contract’s `PUBLISHED`. Leave the manifest intact. Enter `3` as the independent business reference. Set the date to `2026-12-16` and store to `S001`. Check **Definition and evidence confirmed** and click **Validate and run**. Expect **3**. O004 is unpaid and O003 was paid then refunded.
5. Optionally click **Export draft**. Review the query and mapping, click **Review release**, check **Reviewed this version** and click **Publish locally**. Open **Integration** for REST and MCP examples. Continue with [upgrade and rollback](version-reuse.md). Stop with Ctrl+C. Registered versions cannot be overwritten. Use a fresh `--workspace` path to repeat.

![The wizard flags UPPER on line 5 before sample data is needed](media/preflight-error.png)

**Use a custom synthetic scope.** At step 3 use BR021 instead of S001 in both CSVs. Enter the manifest last. Under **Original code (optional)** enter BR021, select S001 and click **Map to sandbox**. Verify the scope columns and trial scope. Existing targets are rejected. This edits only the form, preserves expected totals and grants, and cannot replace a missing manifest. Real grants require host configuration.

**Try a failure.** Leave the manifest blank at step 3 and expect `NOT_READY` on trial. Change expected rows from 4 to 3 and expect `CHECK_FAILED`. Both omit `data`. Restore 4 and rerun before publishing. Upstream must guarantee that the manifest is independent. The wizard cannot establish its origin.

## Estimate the trade-off

[Enter your own hours](https://kufeng76.github.io/datumpact/assess.html?lang=en). Count only future work. Include evidence, grants and initial review in setup. Allow time for communication and regression checks on every client. Count shared work once.

| Illustrative hours | Current | DatumPact |
|---|---:|---:|
| SQL adaptation | 0 | 4 |
| DDL, key and contract | 0 | 4 |
| Batch checks | 0 | 6 |
| Permission binding | 0 | 4 |
| Test and publish | 0 | 2 |
| Connect one client | 0 | 2 |
| Shared work per change | 0 | 2 |
| Testing and edits per client per change | 3 | 0.5 |
| Annual operations | 8 | 12 |

- Initial effort = setup + clients × connection. Annual maintenance = operations + changes × (shared work + clients × per-client work).
- For four clients and six changes a year, initial effort rises from 0 to 28 hours and annual maintenance drops from 80 to 36. The first year goes from **80 to 64 hours**. With uniform savings, payback takes about 7.64 months. One additional client in year one costs 18 or 5 hours respectively.
- Change only the current per-client effort from 3 hours to 2. The first year now costs **56 vs. 64 hours**. Introducing DatumPact adds 8 hours. Check whether a shared service you already run covers your needs.

These figures are assumptions. A script’s runtime cannot predict engineering effort. Measure time by role for one real change and separately track delays and incomplete reports. The calculator assigns no price to reporting errors, infrastructure or approval delays.

**Year-one thresholds.** Six changes per year require at least three clients to save time. Four clients require at least five changes. With four clients and six changes, the first five setup rows break even at 36 hours. Vary one input at a time.

When the query is unsupported, evidence is missing or a lab connector is required, review the gaps first. Open a hypothetical scenario and estimate each additional setup task before comparing hours. Exclude duplicate work from the first five rows. Payback stays hidden while gaps remain.

To test a missing filter, [repair the receipts query and submit it for review](studio-tour.md).
