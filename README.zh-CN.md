# 数契 · DatumPact

**同一条 SQL，让报表和 AI 助手按同一个口径报数。**

用数契把审核过的统计查询发布一次。报表通过 REST 调用，AI 助手通过 MCP 调用。每次查询先检查权限，再按上游独立清单对账。数据没到齐，调用方会拿到原因。

**[在线体验](https://kufeng76.github.io/datumpact/playground.html?lang=zh) · [本机运行](docs/quickstart.zh-CN.md) · [接入 MCP](docs/clients.zh-CN.md) · [English](README.md)**

也可在源码目录直接打开 `docs/media/playground.html`，点「简体中文」离线体验，或[看三分钟录屏](https://kufeng76.github.io/datumpact/?lang=zh)。

本机 Alpha · 源码 `v0.2.0a2` · 向导限单表 SQLite `COUNT(*)`、一个业务日、一个授权范围、一个非负整数。[离线看结果](#今天真的没有延期项目吗) · [贡献指南](CONTRIBUTING.md) · [Studio](docs/studio-tour.zh-CN.md)

## 退款订单不再计入，几个客户端要改 SQL？

日报走 REST，助手走 MCP。把排除退款的条件加在一个产品里，两个客户端保留原请求。发布、升级、回滚后，Studio、REST 与 MCP 的结果都是 **3 → 2 → 3**。四条订单始终全部到齐。发布前仍需和消费方确认新口径。

报表和助手传入的门店与日期不变。 [SQL · REST · MCP](docs/version-reuse.zh-CN.md)

## 今天真的没有延期项目吗？

假设你给项目助手接了一条统计延期项目的 SQL。早上八点，快照表里还没有今天的记录，`COUNT(*)` 返回了 0。日报该写「没有延期项目」，还是「数据还没到」？

![同一个部门先确认 0 项，再模拟清单缺失，控制台停止返回数字，恢复后重新核验](docs/media/demo.gif)

**看上游独立提供的批次清单。** 清单说明这个部门当天的快照是否发布、应该有多少条记录。数契先按日期和部门核对实到数，再执行指标查询。清单核对的是全部快照行，延期项目数可以更少。

下面是同一批合成数据上的实测结果。特别看 **D03**，SQL 返回了看似合理的 1，但还有一条记录没到，日报不能引用它。

| 部门 | 应到 | 实到 | 原始 SQL | 数契核验 | 可报告的 `overdue_count` |
|---|---:|---:|---:|---|---:|
| D01 | 5 | 5 | 2 | OK | 2 |
| D02 | 1 | 1 | 0 | OK | 0 |
| D06 | 0 | 0 | 0 | OK | 0 |
| D04 | 缺清单 | 0 | 0 | NOT_READY | 暂缺 |
| D03 | 2 | 1 | 1 | CHECK_FAILED | 暂缺 |

[查看原始 SQL](examples/project-overdue/query.sql) · [核对模拟清单](examples/project-overdue/tests/fixture.sql) · [复现实验](#亲自核验一次)

## 亲自核验一次

以下命令使用已验证的 v0.2.0a1 安装包。

准备 macOS 或 Linux、Python 3.11+ 和 [uv](https://docs.astral.sh/uv/)。在新的可写目录运行第一条命令查看六个结果，第二条打开 Studio。首次需下载依赖。演示只用合成数据，无需模型、API Key 或 Docker。

```sh
uvx --from https://github.com/kufeng76/datumpact/releases/download/v0.2.0a1/datumpact_runtime-0.2.0a1-py3-none-any.whl datumpact-runtime demo
uvx --from https://github.com/kufeng76/datumpact/releases/download/v0.2.0a1/datumpact_runtime-0.2.0a1-py3-none-any.whl datumpact-runtime console
```

[下载安装包与校验和](https://github.com/kufeng76/datumpact/releases/tag/v0.2.0a1) · [从源码运行](docs/quickstart.zh-CN.md) · [试用反馈](https://github.com/kufeng76/datumpact/issues/new?template=first_run.md)

默认监听 `127.0.0.1:8787`，源码版可切换英文，「接入示例」命令跟随当前工作区，包括自定义的 `--workspace`。工作区位于 `var/console`。看终端的六行结果。只有 `OK` 含 `data`。在浏览器中选择 D06，运行查询，再模拟「清单缺失」，看看 0 怎样变成暂缺。点击「恢复正常」后重查，按 Ctrl+C 停止服务。

[看 3 分钟演示](https://kufeng76.github.io/datumpact/?lang=zh) · [安装 wheel 或排错](docs/commands.zh-CN.md) · [看 Agent 实录](https://kufeng76.github.io/datumpact/?lang=zh#agent) · [下载演示](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4)

[REST](docs/clients.zh-CN.md#rest-判断) · [MCP](docs/quickstart.zh-CN.md#clients) · [接入已有 SQL](docs/sql-migration.zh-CN.md)

## 什么时候值得用

多个客户端重复维护同一指标、上游能提供独立清单时，值得试用。单份稳定报表已有完整服务时，可以沿用现状。缺清单可先用下表预检 SQL 和评估接入成本。复杂联表、企业身份集成和公网生产部署尚未验证。[MySQL 与 Doris](docs/06-M4.md) 仅供本机实验。

| 手头的工作 | 从这里开始 |
|---|---|
| 把认可的业务 SQL 交给同事 | [预检 SQL 和 DDL](docs/sql-migration.zh-CN.md) · [看订单迁移](https://kufeng76.github.io/datumpact/?lang=zh#migration) · [估算接入工时](https://kufeng76.github.io/datumpact/assess.html?lang=zh) |
| 给 Agent 接入日报 | [配置 MCP](docs/04-M2.md) 并用 `mcp --demo` 区分确认零值与未就绪 |
| 让应用复用同一口径 | [通过 REST 查询](docs/04-M2.md#用-rest-复核)并在非 `OK` 时停止汇总 |

![应用和 Agent 通过同一引擎核验指标](docs/media/architecture.zh-CN.svg)

## 从一条 SQL 到两个客户端

![从确认口径到查询](docs/media/workflow.zh-CN.svg)

本机 Qwen 经 MCP 实际查询两个部门后，确认 D06 延期项目为 0，D04 数据暂缺，无法合计。[查看工具调用](https://kufeng76.github.io/datumpact/?lang=zh#agent)。这是一次合成数据演练，调用方仍应检查 `status`。

## 在本机复验订单升级与回滚

[![发布、升级、回滚时 REST、MCP 和控制台的实际响应摘要](docs/media/versions.gif)](https://kufeng76.github.io/datumpact/?lang=zh#versions)

从源码根目录运行。脚本在临时工作区用合成数据模拟审核，核验三个入口的九次查询。

```sh
uv run --locked --no-dev python tools/tour/lifecycle.py
```

[查看 SQL 改动与手动复验步骤](docs/version-reuse.zh-CN.md) · [观看升级与回滚](https://kufeng76.github.io/datumpact/?lang=zh#versions)

## 同一个指标，谁能改、谁能查？

两张入库单，只有一张通过审核。漏掉筛选条件，九项契约测试也能通过。独立业务预期能发现这个错误。[观看 Studio 修正与提审](https://kufeng76.github.io/datumpact/?lang=zh#studio) · [下载 90 秒录屏](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/studio.mp4)

[入库单演练](docs/studio-tour.zh-CN.md)用同一个 `stock.receipts` 走完开发、退回重提、审核和消费授权。业务方改为统计全部登记单据后，审核人可对照两版 SQL。原请求在控制台、REST、MCP 依次得到 **1 → 2 → 1**，最后一次由运维回滚。支持管理员单人试用，辅助默认离线。演练只用本机合成数据。

![审核人在发布前核对口径、SQL 和验证结果](docs/media/studio-diff.png)

## 深入了解

[命令与排错](docs/commands.zh-CN.md) · [SQL 制作向导](docs/05-M3.md) · [REST 与 MCP](docs/04-M2.md) · [产品定位](docs/01-product.md) · [路线图](docs/03-roadmap.md)

[验收记录](docs/STATUS.md) · [参与贡献](CONTRIBUTING.md) · [安全报告](SECURITY.md) · [版本记录](CHANGELOG.md) · [第三方声明](THIRD_PARTY_NOTICES.md)

**参与开发**　[挑选第一项任务](CONTRIBUTING.md)或[反馈试用卡点](https://github.com/kufeng76/datumpact/issues/new/choose)。只提交合成样例，不附密钥或业务数据。

[工程架构](docs/09-Architecture.md) · [产品战略](docs/PRODUCT_STRATEGY.md) · [团队权限](docs/08-Team.md) · [Studio 操作](docs/07-Studio.md) · [治理](GOVERNANCE.md)

DatumPact Spec（DPS）定义产品包，DatumPact Runtime（DPR）执行检查与查询，DatumPact Studio 用于制作和审核。源码入口 `PYTHONPATH=src .venv/bin/python -m dpr demo` 继续可用。

[Apache-2.0](LICENSE) · [Good first issues](docs/first-contributions.md) · [GitHub](https://github.com/kufeng76/datumpact)
