# One metric change across three clients

[Home](../README.md) · [简体中文](version-reuse.zh-CN.md) · [Estimate migration](sql-migration.md) · [Watch the 1:44 walkthrough](https://kufeng76.github.io/datumpact/?lang=en#versions) · [Captions](media/versions.en.srt)

**The business wants to exclude refunds from paid orders.** A report uses REST, an assistant uses MCP and operations uses the console. All three query `orders.valid_count` for the same store and date. Change the filter in the product. Each client sees the active version on its next request with the same calling code.

![Version 1.0.0 returns 3, version 1.1.0 excludes refunds and returns 2, rollback restores 3](media/order-versions.en.svg)

## Reproduce with one command

Use macOS or Linux, Python 3.11+ and uv. [Get the source](sql-migration.md) and run from the repository root. First run requires a package index or cache.

```sh
uv run --locked --no-dev python tools/tour/lifecycle.py
```

The [script](../tools/tour/lifecycle.py) starts a loopback console in a disposable workspace, tries synthetic orders and simulates review. It makes real requests via REST, a single MCP SDK session and the console query endpoint. It prints each version, status, count and trace ID, then removes the workspace. No separate console, model or API key is required.

| Step | Active version | REST | MCP | Console | Why |
|---|---|---:|---:|---:|---|
| Publish | 1.0.0 | 3 | 3 | 3 | O001, O002 and O003 were paid |
| Review and upgrade | 1.1.0 | 2 | 2 | 2 | Exclude refunded O003 |
| Roll back | 1.0.0 | 3 | 3 | 3 | Include O003 again |

Expect nine `OK` responses and a final `PASS`. The script also compares request and output schemas across versions. All four [source rows](../examples/wizard/orders/rows.csv) stay the same. The manifest still expects four, including unpaid O004. The video and GIF show selected fields from the actual responses side by side.

![Results at each stage with version, status and trace ID prefixes](media/versions.gif)

## Upgrade and roll back by hand

1. [Publish the order example](sql-migration.md) as 1.0.0 in your own console. The disposable script leaves no products here. Keep the calls from **接入示例** (client examples) and verify 3 in **查询工作台** (query).
2. Choose **版本管理** (versions) → **创建新版本** (new version). Keep the product ID. Set version `1.1.0` and description “Paid orders excluding refunds”. Compare [v1.sql](../examples/wizard/orders/v1.sql) with [v1_1.sql](../examples/wizard/orders/v1_1.sql).

```diff
   AND status = 'PAID'
+  AND refunded = 0
```

3. Provide the same DDL, rows and manifest in that order. Confirm `order_id`, `PUBLISHED` and the original parameters. Enter `2` as the new independent reference. Trial returns 2 while consumers still see 3. Review the definition and publish. Query again and expect 2 on 1.1.0.
4. Choose **版本管理** → **回滚版本** (roll back) → **确认回滚** (confirm). Return to **查询工作台**. Repeat the same requests and expect 3 on 1.0.0. The previous reviewed version must still pass binding and compatibility checks.

If a stale page detects a version change, select **刷新并重查**. For separate reviewer and reader sessions, [try the Studio team walkthrough](studio-tour.md).

## Check the product in your running console

Choose **接入示例 → 复制验证命令**. Execute in a second terminal in the same repository root. This example checks orders in the default workspace.

```sh
.venv/bin/python tools/tour/query.py --product orders.valid_count --params '{"order_date":"2026-12-16","store_id":"S001"}' --version 1.0.0 --field order_count --expect 3
```

Expect `PASS REST + MCP 1.0.0 order_count = 3`. Generated checks pin the version. Copy again after publication. For a count assertion add `--expect 2` before the final `--` for 1.1.0, or `--expect 3` after rollback. To follow the active version, omit `--version` and `--expect`. Both clients must still agree on the product, output and active version. Omit `--field` to read it from the active contract. With no arguments the script checks only `sandbox.volume`.

Pass `--product` and `--params` together. Append e.g. `-- var/my-trial 8888` to specify a workspace and port. The script reads the consumer token from that workspace. The command contains no key. Check paths and scope codes before sharing it. For 404 check publication, workspace, product name and access.

## What stays the same in each client?

For REST, use consumer credentials with `POST /v1/products/orders.valid_count/query` and this body.

```json
{"order_date":"2026-12-16","store_id":"S001"}
```

After MCP initialization, call `query_product` with these arguments.

```json
{"product_id":"orders.valid_count","parameters":{"order_date":"2026-12-16","store_id":"S001"}}
```

Check `status` first. Only read `data.order_count` on `OK`. If results differ, compare `product`, `version`, parameters and `trace_id`, verify both clients use the same workspace and check caches. See the [quickstart](quickstart.md) for commands and access details.

**Confirm the meaning with consumers.** Sharing avoids editing SQL in each client. Still notify users, update definitions and test caches and historical reports. Activation does not push updates or rewrite yesterday’s reports. If some users still need refunds included or schemas are incompatible, create a separate product ID and migrate in stages. This rehearsal uses local synthetic data and one local administrator. It does not demonstrate atomic cutover across services or production approvals.
