# 数契 · DatumPact

**让 AI Agent 和业务应用复用已有 SQL，数据没到齐时拒绝报数。** 一次定义统计口径、权限和质量规则，通过 REST 与 MCP 交付。

[English](README.md) · [5 分钟体验](docs/quickstart.zh-CN.md) · [在线演示](https://kufeng76.github.io/datumpact/?lang=zh) · [Agent 实录](https://kufeng76.github.io/datumpact/?lang=zh#agent) · [下载 3 分钟演示 MP4](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4) · [Apache-2.0](LICENSE)

## 今天真的没有延期项目吗？

假设你给项目助手接了一条统计延期项目的 SQL。早上八点，快照表里还没有今天的记录，`COUNT(*)` 返回了 0。日报该写「没有延期项目」，还是「数据还没到」？

![同一个部门先确认 0 项，再模拟清单缺失，控制台停止返回数字，恢复后重新核验](docs/media/demo.gif)

**看上游独立提供的批次清单。** 清单说明这个部门当天的快照是否发布、应该有多少条记录。数契先按日期和部门核对实到数，再执行指标查询。清单核对的是全部快照行，延期项目数可以更少。

下面是同一批合成数据上的实测结果。特别看 **D03**，SQL 返回了看似合理的 1，但还有一条记录没到，日报不能引用它。

| 部门 | 应到 | 实到 | 原始 SQL | 数契核验 | 可报告 |
|---|---:|---:|---:|---|---:|
| D01 | 5 | 5 | 2 | OK | 2 |
| D02 | 1 | 1 | 0 | OK | 0 |
| D06 | 0 | 0 | 0 | OK | 0 |
| D04 | 缺清单 | 0 | 0 | NOT_READY | 暂缺 |
| D03 | 2 | 1 | 1 | CHECK_FAILED | 暂缺 |

[查看原始 SQL](examples/project-overdue/query.sql) · [核对模拟清单](examples/project-overdue/tests/fixture.sql) · [复现实验](#亲自核验一次)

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

终端显示六个场景。D06 确认 0 项，D04 未就绪，D03 对账失败。表格中的 `-` 代表不能报数。管道和重定向仍输出逐行 JSON，也可显式指定 `demo --format json` 或 `demo --format table`。只有 `OK` 带 `data`。

```sh
# 复现上表的五个部门，原始 SQL 仅在内置合成数据上对照
.venv/bin/python tools/tour/compare.py

# 打开本机控制台
PYTHONPATH=src .venv/bin/python -m dpr console
```

浏览器中选择 D06，点击「运行查询」，再选「清单缺失」并重跑。点击「恢复正常」再次核验。停止服务按 Ctrl+C。

## 从一条 SQL 到两个客户端

![定义指标，核验样本与清单，试跑并审核，再用 REST 和 MCP 查询](docs/media/workflow.zh-CN.svg)

[![播放数契演示](docs/media/cover.svg)](https://kufeng76.github.io/datumpact/?lang=zh)

[核验零值](https://kufeng76.github.io/datumpact/?lang=zh#zero) · [制作产品](https://kufeng76.github.io/datumpact/?lang=zh#build) · [双协议调用](https://kufeng76.github.io/datumpact/?lang=zh#clients) · [真实 Agent 问答](https://kufeng76.github.io/datumpact/?lang=zh#agent)

**两个部门可以合计报零吗？** 本机 Qwen 模型通过 MCP 检索、读取产品说明，再查两个部门，回答「12月16日D06延期项目0个；D04数据暂缺，无法合计。」这是一次合成数据实录。模型按提示遵循返回状态，调用方仍需检查 `status`。

[下载完整录屏](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4) · [中文字幕](docs/media/tour.zh-CN.srt) · [英文字幕](docs/media/tour.en.srt) · [按图操作并用两种客户端复核](docs/quickstart.zh-CN.md)

## 深入了解

[命令与排错](docs/commands.zh-CN.md) · [SQL 制作向导](docs/05-M3.md) · [REST 与 MCP](docs/04-M2.md) · [产品定位](docs/01-product.md) · [路线图](docs/03-roadmap.md)

[验收记录](docs/STATUS.md) · [参与贡献](CONTRIBUTING.md) · [安全报告](SECURITY.md) · [版本记录](CHANGELOG.md) · [第三方声明](THIRD_PARTY_NOTICES.md)
