# Engineering history · 历史任务索引

**Looking for a task?** [Start with open contributions / 查看本期任务](first-contributions.md). The local DP identifiers below document milestone scope. They are not current assignments.

## M1 · Historical acceptance scope

These are local work IDs, not live GitHub issues. Use each section as the body of a separate issue or local review. Acceptance details are in [M1](02-M1.md). Suggested order is DP-01 → DP-02 → DP-03 → DP-04 → DP-05 → DP-06. Each change should retain a green reference run. If the adapter is introduced before all cases work, keep the failing branch local until the complete runtime suite passes.

## DP-01 · Validate and compile a local DPS package

**Scope** · Resolve local paths and validate the two fixed schema versions, product and contract identities, references, input parameters, scoped reads, supported quality rules and output shape. Reject unsupported required behavior at load time.

**验收** · 两个现有目录都能编译。构造悬空依赖、路径越界、字段不匹配、重复 ID、写 SQL、缺范围过滤、未知强制规则等反例，错误能指出文件与字段。对照 M1-05。

## DP-02 · Authorize and read one SQLite snapshot

**Scope** · Enforce a trusted principal, valid closed business date and exact allowlisted scope. Reject invalid requests before reading tables. Bound all phases by one timeout. Release transaction resources on every exit.

**验收** · 追踪 SQL 证明拒绝请求没有读取业务表。用文件型 WAL 两连接在清单检查后注入提交，当前请求维持原视图，下次读到新视图。请求结束后宿主连接可复用。对照 M1-06、07。

## DP-03 · Run manifest, contract checks and metric

**Scope** · Run all checks and the metric through the same executor. Only publish data on OK. Emit bounded, redacted diagnostics, stage, failure rule, version and trace ID.

**验收** · 测试空批次、缺失清单、多条清单、漏传、重复、非法计划日期、负值、列名错误、多行、超时及源端异常。使用运行时身份和注入时钟。核对两套 runtime.yaml 与 M1-06。

## DP-04 · Wire acceptance and prove portability

**Scope** · Implement `dpr.acceptance.build` as a thin adapter. Exercise the two fixture packs and the independently generated inventory variant. The core cannot import test helpers or look up labels or counts.

**验收** · 正式目标显示 `TARGET src/dpr` 和 24/24。第三个变体更换表、字段、输出名、规则、状态、输入数据后仍正确。保持原始用例不变。对照 M1-01、02、04。

## DP-05 · Provide an offline CLI

**Scope** · Add `python -m dpr validate` and `python -m dpr demo` using the same runtime. Only the built-in synthetic demo may create fixture tables. Keep regular validation free of sample execution.

**验收** · 从项目根目录复现 M1-03 六个结果。按 `docs/02-M1.md` 支持单产品传参，添加以子进程验证退出状态与结果的独立测试。输出标明 Demo，方便非开发者解读。

## DP-06 · Make the build reproducible

**Scope** · Check onboarding in a fresh directory. Require the explicit `--m1` gate in the workflow after M1. Cover CLI failures and integration safety. Summarize residual risks in the handoff.

**验收** · 更新双语 README、状态、变更记录，在工作流和本地同时启用严格模式。逐行记录 M1-01～08 的命令、实际证据和缺口。生成本地 PR 草稿。不得声称已在未测试的平台通过。

## Early examples · 历史小任务

- **DP-07 · Documentation** — Add a worked example explaining why S002 is a real zero and S005 is unknown. Include the fixture and assertion paths.
- **DP-08 · Tests** — After DP-01, test a mismatched output column and prove the loader or runtime rejects it without exposing a business value.

Suggested labels are `area:runtime`, `area:docs`, `type:bug`, `type:feature`, `good first issue`. No label, milestone or remote issue is created by this repository.

## M2 · Local delivery index

| Task | Scope | Reproduction |
|---|---|---|
| DP-09 | SQLite registry, product identity and immutable versions | tests.test_catalog |
| DP-10 | Directory and ZIP intake, limits, hash verification | tests.test_catalog |
| DP-11 | Trial, review, activation, disable, rollback and recovery | tests.test_deploy, tests.test_admin |
| DP-12 | Authenticated loopback REST | tests.test_transports.Rest |
| DP-13 | MCP stdio tools and parity | tests.test_transports.Protocols |
| DP-14 | Scoped observations and trace lookup | tests.test_transports.Observations |
| DP-15 | Concurrent switching, restart and dual-protocol acceptance | tests.test_admin.Switch, tools/demo_m2.py |

Run `uv run --locked python tools/ci.py --m2`. See [local operations](04-M2.md). These identifiers refer to local tasks only.

## M3 · Local console and SQL authoring

| Local task | Scope | Evidence |
|---|---|---|
| DP-16 | Review M2 binding, visibility and input handling | tests.test_m2_review |
| DP-17 | Isolated loopback console, identity and query evidence | tests.test_console |
| DP-18 | Product search, lineage and built-in fault scenarios | tools/browser_m3.py |
| DP-19 | SQL, declarative DDL, CSV and manifest intake | tests.test_builder |
| DP-20 | Draft ZIP, reviewed activation and recovery | tests.test_console, tools/browser_m3.py |
| DP-21 | Strict browser acceptance and first-use timings | [M3 guide](05-M3.md), [results](STATUS.md) |

These task labels are local to this repository.

## M4 · Local read-only integration

| Local task | Scope | Evidence |
|---|---|---|
| DP-22 | Host-only lab bindings and optional driver | tests.test_lab |
| DP-23 | InnoDB snapshot, concurrent commit, server timeout and session cleanup | tools/lab_m4.py mysql |
| DP-24 | Single-statement Doris event count and independent batch reconciliation | tests.test_lab, tools/lab_m4.py doris |
| DP-25 | Protocol verification, local metrics and pilot readiness | tools/ci.py --m4, [pilot checklist](06-M4.md) |

These identifiers are local. No customer environment or production rollout is implied.
