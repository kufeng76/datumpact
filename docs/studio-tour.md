# Take an existing SQL query through Studio and team review

The source build offers **English** on the sign-in page and header. It remembers the choice for this browser origin. Follow **Studio → Create from SQL → Parse SQL → Confirm mapping → Validate and run → Review release → Publish locally**. Use **Versions → Compare versions** or **Roll back**, and **Integration** for both clients. The v0.2.0a1 download and recordings retain Chinese controls. Original SQL, definitions and reviewer notes stay in their source language. Offline assistance still expects the Chinese pattern shown below.

[Home](../README.md) · [简体中文](studio-tour.zh-CN.md) · [90-second recording](https://kufeng76.github.io/datumpact/?lang=en#studio) · [MP4](media/studio.mp4) · [English captions](media/studio.en.srt)

Two receipts arrived. Only one was approved. An existing query counts both. Catch the mistake, review the fix, then change the definition and roll it back while the app and agent keep using the same request.

| What do you want to check? | Where to start |
|---|---|
| Will my SQL work? | Steps 1–2 use a restricted SQLite single-table count. Check [fit and effort](sql-migration.md) for more complex queries. |
| Can I detect a wrong business number? | Steps 3–4 use an independent reference value and offline assistance. No model required. |
| Who can publish? What will clients need to change? | Choose the team route in step 1 and follow through steps 5–6 in the same workspace. |

## 1. Start a fresh local workspace

Use macOS or Linux, Git, Python 3.11+ and uv. In an existing checkout run just the last two lines. Use synthetic data only. Choose **English** in each browser profile to match the steps below. The screenshots show the Chinese UI.

```sh
git clone https://github.com/kufeng76/datumpact.git
cd datumpact
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr console
```

- **Solo**   Stay in the administrator session. Administrators can review and publish directly. Local approval does not enforce separation of duties.
- **Team**   As administrator, open **Team & access → Add member** and issue individual keys for the **Developer**, **Reviewer** and **Operator** roles. Open `http://127.0.0.1:8787` in independent browser profiles or contexts and enter each member’s key. Keep the administrator launch URL private. Use the developer session for steps 2–4. Add a reader after the first publication in step 5.

## 2. Import the existing query

Open **Studio → Create from SQL** or **New product → Use existing SQL**. Both run the same checks and suggest defaults. Enter `stock.receipts` as the ID, “Approved receipts by warehouse and day” as the definition and `1.0.0` as the version. Use the simulated S001–S007 grant.

![The developer’s Studio workspace](media/studio-start.png)

Paste the [DDL](../examples/wizard/receipts/schema.sql) and [existing query](../examples/wizard/receipts/all.sql) into their respective fields.

```sql
CREATE TABLE receipts (
  received_on DATE NOT NULL,
  warehouse TEXT NOT NULL,
  receipt_id INTEGER NOT NULL,
  phase TEXT NOT NULL
);
```

```sql
SELECT COUNT(*) AS receipt_count FROM receipts
WHERE received_on = :biz_day AND warehouse = :site
```

Click **Parse SQL**. A blank ID would produce `sandbox.receipt_count`. Enter the [sample](../examples/wizard/receipts/rows.csv) followed by the [independent upstream manifest](../examples/wizard/receipts/manifest.csv). Editing the sample clears the manifest.

```csv
received_on,warehouse,receipt_id,phase
2026-12-16,S001,1,OK
2026-12-16,S001,2,HOLD
```

```csv
received_on,warehouse,state,expected_rows
2026-12-16,S001,READY,2
```

Click **Confirm mapping** and check `receipt_id`, `2026-12-16`, `S001` and `READY`. A state mismatch shows the manifest line and both values. Verify the upstream agreement first. Never mark a pending batch ready to pass a check.

## 3. See a wrong count pass nine tests

Leave the expected business count blank. Check **Definition and evidence confirmed**, then **Validate and run**. The result is **2**. Nine synthetic tests check batch handling, grants and failure behavior. They cannot tell which receipts qualify. Hold off on publication.

![Nine contract checks passed, business count still unverified](media/studio-unchecked.png)

Click **Back**. Enter the independently verified business count **1**, confirm and retry. Keep the manifest at **2** rows. Expect `CHECK_FAILED` with the number withheld and publication blocked. Obtain a reference from the business owner before testing your own metric.

## 4. Review an assisted fix

Click **Repair SQL**. For offline rules paste this exact sentence and choose **Generate suggestion**.

> 按 received_on 和 warehouse 统计 phase 为 OK 的记录数

Check the new `phase = 'OK'` condition and the original `biz_day`, `site` and `receipt_count` names. You can also use the [corrected SQL](../examples/wizard/receipts/approved.sql) manually. A change of date or scope column stops the repair. Rephrase the request. Only include non-sensitive information in the prompt.

![Compare both queries before adopting the proposed fix](media/studio-repair.png)

Select **Apply suggestion**, parse again, check the mappings, confirm the definition and retry. The sample, manifest and reference value should be intact. Look for **1**, **9/9** contract checks and a business match. Download the report from the test details.

For optional local inference, set `DPR_OLLAMA_MODEL` to an installed model before starting the console. Use a trusted local Ollama instance. The assistant sends the request and schema context to the model. It excludes the old SQL, sample, manifest, reference value and credentials. See [configuration details in Chinese](07-Studio.md#自然语言辅助).

## 5. Return, resubmit and grant access

1. The developer selects **Submit for review → Confirm submission**. In **Reviews**, the reviewer refreshes and opens **Review candidate**. Check the definition, SQL, contract tests and reference status.
2. Optionally choose **Return for changes**, select a reason and ask “Are pending receipts included?” The developer refreshes **Reviews** and chooses **Open returned draft**. Clarify the definition, provide both CSVs and the expected count again, retry and resubmit. Drafts store only definitions. If the revision changed, inspect the latest draft in Studio.
3. The reviewer confirms and publishes. Solo users choose **Review release** directly. The administrator refreshes **Team & access** and adds a reader (Consumer) with **stock.receipts / S001**. The reader should see **1**. Keep the server running. A restart invalidates pending submissions.
4. As administrator open **Integration → Copy check command**. Run the command in a second terminal from the same checkout. The following example uses the default port, workspace and host consumer token. Console member keys and their grants are separate from REST and MCP access.

```sh
.venv/bin/python tools/tour/query.py --product stock.receipts --params '{"biz_day":"2026-12-16","site":"S001"}' --field receipt_count --expect 1
```

This command follows the active version. The command copied in the UI pins the current version, so copy it again after switches. To check `receipt_count` in a real agent, use [OpenCode with this workspace](04-M2.md#opencode-接入实测). An isolated `--demo` host cannot see the product.

## 6. Change the definition and roll back

The business now wants all registered receipts, including HOLD. Notify consumers first. Use a separate product ID if they still need the original definition.

The developer opens **Studio → Continue editing** and sets `1.1.0`. Solo users choose **Versions → New version**. Update the definition and use the unfiltered SQL from step 2. Provide the same CSVs and the new independent count **2**. Retry and submit. Have the reader check the old value before approval.

![Reviewer compares both definitions and SQL versions](media/studio-diff.png)

| Action | Reader | REST and MCP |
|---|---|---|
| 1.0.0 active, 1.1.0 pending | 1 | `--expect 1` |
| Approve 1.1.0 | 2 | `--expect 2` |
| Operator refreshes, selects product and rolls back to 1.0.0 | 1 | `--expect 1` |

When a stale page detects a version change it clears the result. Choose **Refresh and query**. Inspect production-path calls, versions and trace IDs in **Monitoring**. Log out and stop the server with Ctrl+C. Production identity, independent approvals, past reports and caches still require separate planning.

[Role boundaries (中文)](08-Team.md) · [Monitoring (中文)](07-Studio.md#m63--运行监控与质量运营) · [Order upgrade walkthrough](version-reuse.md)
