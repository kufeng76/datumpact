# 数契 · DatumPact

**把已有 SQL 变成应用和 AI Agent 都能调用的数据产品。** 每次查询先核实权限和批次完整性，只有检查通过才返回数字。

[English](README.md) · [5 分钟体验](docs/quickstart.zh-CN.md) · [下载 3 分钟演示 MP4](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4) · [Apache-2.0](LICENSE)

## 今天真的没有延期项目吗？

假设你给项目助手接了一条统计延期项目的 SQL。早上八点，快照表里还没有今天的记录，`COUNT(*)` 返回了 0。日报该写「没有延期项目」，还是「数据还没到」？

![同一个部门先确认 0 项，再模拟清单缺失，控制台停止返回数字，恢复后重新核验](docs/media/demo.gif)

**看上游独立提供的批次清单。** 清单说明这个部门当天的快照是否发布、应该有多少条记录。数契先按日期和部门核对实到数，再执行指标查询。清单核对的是全部快照行，延期项目数可以更少。

![内置样例中，D06 应到和实到都是 0，可以报告 0。D04 缺少清单，需要等待确认](docs/media/zero.zh-CN.svg)

## 什么时候值得用

| 你在做什么 | 数契能帮你做什么 |
|---|---|
| 给 AI 助手接入日报 | 通过 MCP 查询已审核的产品。数据没到时，助手收到明确状态，可以告诉用户稍后再查 |
| 给多个应用提供同一个指标 | 通过 REST 复用产品名、参数和版本，统一执行授权、对账和查询 |
| 把业务认可的 SQL 交给其他人使用 | 在本机向导里核对口径、试跑样本、导出产品包，审核后再发布 |

![应用通过 REST、Agent 通过 MCP 调用同一个运行时，由其检查并只读查询数据源](docs/media/architecture.zh-CN.svg)

**选型边界**　当前是 `v0.1.0a3` 源码预览。向导支持单表 SQLite `COUNT(*)`、一个业务日、一个授权范围和一个非负整数结果。若上游无法提供独立依据，就无法确认批次完整。任意 SQL、复杂联表、企业身份集成和公网生产部署超出本版范围。[MySQL 与 Doris](docs/06-M4.md) 仅供独立实验。

## 亲自核验一次

在 macOS 或 Linux 上准备 Git、Python 3.11+ 和 [uv](https://docs.astral.sh/uv/)。首次同步需要依赖缓存或包索引。使用内置合成数据，无需模型、API 密钥、Docker 或企业数据库。

```sh
git clone https://github.com/kufeng76/datumpact.git
cd datumpact
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr demo
```

比较第二、三行。D06 返回 `OK` 和 `data.overdue_count = 0`，D04 返回 `NOT_READY`，没有 `data`。再看 D03 的 `CHECK_FAILED` 和 S009 的 `FORBIDDEN`。这几次拒绝都是预期行为。

```sh
PYTHONPATH=src .venv/bin/python -m dpr console
```

浏览器中选择 D06，点击「运行查询」，再选「清单缺失」并重跑。点击「恢复正常」再次核验。停止服务按 Ctrl+C。

## 从一条 SQL 到两个客户端

![定义指标，核验样本与清单，试跑并审核，再用 REST 和 MCP 查询](docs/media/workflow.zh-CN.svg)

[完整录屏](docs/media/tour.mp4) · [中文字幕](docs/media/tour.zh-CN.srt) · [英文字幕](docs/media/tour.en.srt) · [按图操作并用两种客户端复核](docs/quickstart.zh-CN.md)

## 深入了解

[命令与排错](docs/commands.zh-CN.md) · [SQL 制作向导](docs/05-M3.md) · [REST 与 MCP](docs/04-M2.md) · [产品定位](docs/01-product.md) · [路线图](docs/03-roadmap.md)

[验收记录](docs/STATUS.md) · [参与贡献](CONTRIBUTING.md) · [安全报告](SECURITY.md) · [版本记录](CHANGELOG.md) · [第三方声明](THIRD_PARTY_NOTICES.md)
