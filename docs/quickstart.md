# Five-minute quickstart

Share one SQL metric with a REST report and an MCP agent. [Interactive replay](https://kufeng76.github.io/datumpact/playground.html?lang=en) · [Connect clients](#clients). Studio v0.2.0a2 supports English and Chinese. The v0.2.0a1 download below has a Chinese UI. For an offline replay, open `docs/media/playground.html` from the checkout.

[Home](../README.md) · [简体中文](quickstart.zh-CN.md) · [Video tour](https://kufeng76.github.io/datumpact/?lang=en) · [English captions](media/tour.en.srt)

Have SQL already? [Estimate integration work](sql-migration.md) · [Verify upgrade and rollback with two clients](version-reuse.md) · [Review an assisted SQL fix in Studio](studio-tour.md)

**Video chapters**　00:00 Daily report · 00:25 Verify zero · 01:06 Build from SQL · 02:03 Query both protocols

**Write one sentence for a daily report.** How many projects were overdue in D06 and D04 on December 16, 2026? Can you report zero for both departments combined?

Aim to finish steps 1 and 2 in five minutes after setup. The SQL and client exercises are optional. All records are synthetic. You need no model, external account or Docker.

<a id="run-a-downloaded-wheel"></a>

## Try the release wheel

The commands fetch the wheel from [GitHub Releases](https://github.com/kufeng76/datumpact/releases/tag/v0.2.0a1). Start in a fresh writable folder on macOS or Linux with Python 3.11+ and uv. Dependencies download on first use.

```sh
uvx --from https://github.com/kufeng76/datumpact/releases/download/v0.2.0a1/datumpact_runtime-0.2.0a1-py3-none-any.whl datumpact-runtime demo
uvx --from https://github.com/kufeng76/datumpact/releases/download/v0.2.0a1/datumpact_runtime-0.2.0a1-py3-none-any.whl datumpact-runtime console
```

Query D06 in the console and simulate a missing manifest. Press Ctrl+C to exit. The workspace lives in `var/console` under the launch directory. Save your drafts before removing it. Run the verification command from **接入示例** in that same directory. Commands below that use `tools/` require the full source checkout.

Have the v0.2.0a2 wheel (`datumpact_runtime-0.2.0a2-py3-none-any.whl`)? Use the [local file instructions](commands.md). Skip the source setup if you only want the installed demo.

## 1. Read two responses

Use macOS or Linux with Git, Python 3.11+ and [uv](https://docs.astral.sh/uv/). Skip the first two lines if you are in the source root. The initial sync needs a package index or cached dependencies.

```sh
git clone https://github.com/kufeng76/datumpact.git
cd datumpact
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr demo
```

Find D06 and D04 in the terminal table. Compare `0` with `-`. Piped output and single-product queries use JSON. Inspect the full responses and compare them with the underlying SQL.

```sh
PYTHONPATH=src .venv/bin/python -m dpr demo --format json
.venv/bin/python tools/tour/compare.py
```

The comparison uses only built-in fixtures. D03 counts one, but only one of two expected records arrived. Use only the Verified column for reporting. Here are selected JSON fields for D06 and D04.

![Verified zero versus missing manifest](media/zero.en.svg)

```json
{"scenario":"D06","status":"OK","data":{"overdue_count":0}}
```

```json
{"scenario":"D04","status":"NOT_READY","stage":"manifest"}
```

**Report zero for D06. D04 is pending, so the combined total is unknown.** The [synthetic upstream manifest](../examples/project-overdue/tests/fixture.sql) marks D06 ready with zero expected rows. Zero arrived. D04 has no manifest. Check `status` before reading `data`, which appears only on `OK`.

| Scope | Expected | Action |
|---|---|---|
| D01, D06 | `OK`, 2 and 0 | Report each verified count |
| D04 | `NOT_READY` | Wait for the manifest |
| D03 | `CHECK_FAILED`, rule `reconcile` | Keep the trace ID and check expected versus received rows |
| S001, S009 | 3 passages, `FORBIDDEN` | S009 is outside the caller's scope. Withhold its count. |

## 2. Make a number disappear

```sh
PYTHONPATH=src .venv/bin/python -m dpr console
```

Use a fresh checkout for the trial. Leave this terminal running. Select **English** on the source build. The console opens at `127.0.0.1:8787` by default.

![Query parameters, simulation controls, decision and checks](images/console.png)

1. Choose **部门延期项目** (Overdue projects). Keep 2026-12-16. D01 shows 2. Select D06 and click **运行查询** (Run query). Inspect the zero and the checks beside it.
2. Stay on D06. Select **清单缺失** (Missing manifest) and run again. Look for `NOT_READY` and a missing metric. Click **恢复正常** (Restore) to recheck and get zero again.
3. Switch to D01, select **对账不符** (Count mismatch) and run again. Find `reconcile`. Restore to get 2. The simulation affects only the sandbox.

If you have only a business table and no independent evidence of delivery, arrange for that evidence before relying on completeness checks.

## Optional A · Turn SQL into a product

![Station query and schema in the local wizard](media/wizard.png)

1. Click **新建数据产品** (New product) → **收费站通行量** (Station traffic). Keep `sandbox.volume`. Compare the [query](../examples/station-volume/query.sql) with the [schema](../examples/wizard/station/schema.sql). Click **解析 SQL** (Parse SQL).
2. Compare the [sample](../examples/wizard/station/rows.csv) with the [manifest](../examples/wizard/station/manifest.csv). Four events arrived. Three belong to S001 and one to S002. Keep the supplied values and click **确认字段映射** (Confirm mapping).
3. Review the unique key, ready state, date and station. Enter `3` as this example’s independent business reference. Tick the confirmation and click **验证并试跑** (Validate and run). Expect three passages. You can export a five-file draft.
4. To follow the video, click **审核发布** (Review release), review the synthetic example, check the confirmation and click **确认发布** (Publish locally). The workspace stores this version. If that version already exists, reuse the matching demo version or use a fresh trial directory.

<a id="clients"></a>

## Optional B · Verify REST and MCP

[Standalone REST and MCP clients, Codex and OpenCode](clients.md). Run either from the synced source root.

```sh
.venv/bin/python tools/client.py rest
.venv/bin/python tools/client.py mcp
```

**Try the built-in products without creating one.** Run this command from another terminal in the repository root. Two real clients query a temporary host that is cleaned up on exit.

```sh
uv run --offline --locked --no-dev python tools/demo_m2.py
```

Look for `PASS M2 REST + MCP 6/6`. The protocols agree on all six decisions. This exercise uses no third-party model.

**Orders or your own query.** Use **Integration → Copy check command** (接入示例 → 复制验证命令). See [checking the current product](version-reuse.md).

**Station example only (sandbox.volume).** Keep the console running. From a second terminal in the same source directory, run the following command.

```sh
.venv/bin/python tools/tour/query.py
```

The [client example](../src/dpr/cli/verify.py) reads the workspace consumer token, then queries `sandbox.volume` via HTTP and MCP stdio. Both should return `OK` and `vehicle_count = 3`. If you changed the workspace or port, append the directory and port in that order.

The script compares both business responses, including versions. After upgrading to 1.1.0 and excluding E001 as in the [wizard guide](05-M3.md), both should return 2. Run `.venv/bin/python tools/tour/query.py --expect 2` for an additional business assertion. After rollback to 1.0.0, use `--expect 3`.

For your app, copy the REST command from **接入示例** (Integration). The source examples use the active workspace. For the default workspace, configure a stdio client to launch `.venv/bin/python -m dpr --home var/console mcp` in the repository root with `PYTHONPATH=src`. Supply `DPR_TOKEN` from `var/console/consumer.key` through the process environment. After initialization, use `search_products`, inspect parameters with `describe_product`, then call `query_product`. Keep tokens, admin keys and launch links out of prompts.

## Optional C · Watch a real agent

[Play the recording](https://kufeng76.github.io/datumpact/?lang=en#agent) · [Download MP4](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/agent.mp4)

If Ollama is running locally with a tool-capable model installed, run `.venv/bin/python tools/tour/agent.py --model qwen3.8:27b`. The example creates a temporary host and uses synthetic inputs. Check the tool log for discovery, parameters, a verified zero for D06 and a pending D04. Verify that the answer withholds the combined total. Model behavior varies. All earlier steps work without a model.

## Troubleshooting and cleanup

- Missing `dpr` import? Check your directory, the sync result and `PYTHONPATH=src`. These development commands run from source.
- Browser or port issue? Run `PYTHONPATH=src .venv/bin/python -m dpr console --no-open --port 0`. Open the printed local address and enter the contents of the file indicated by `key_file` locally.
- Missing product? Check activation, directory and port. The automated walkthrough has a separate temporary host.
- Stop the console with Ctrl+C. Close the tab and separate clients. Keep any drafts you need. Remove only disposable `var/console` and `.venv` directories created for this trial. The workspace contains credentials and published versions.

[Local commands](commands.md) · [Wizard limits (中文)](05-M3.md) · [Protocol table (中文)](04-M2.md) · [Reproduce the video](../tools/tour/README.md)
