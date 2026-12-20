# 5 分钟体验数契

同一条 SQL 供 REST 报表和 MCP 助手复用。[免安装交互回放](https://kufeng76.github.io/datumpact/playground.html?lang=zh) · [直接接入](#clients)。Studio v0.2.0a2 支持中英文切换。下方 v0.2.0a1 安装包的界面为中文。离线可直接打开源码中的 `docs/media/playground.html`，选择「简体中文」。

[首页](../README.zh-CN.md) · [English](quickstart.md) · [完整录屏](https://kufeng76.github.io/datumpact/?lang=zh) · [中文字幕](media/tour.zh-CN.srt)

已有业务 SQL？[判断接入成本](sql-migration.zh-CN.md) · [让两个客户端复验升级和回滚](version-reuse.zh-CN.md) · [Studio 辅助修正与团队审核](studio-tour.zh-CN.md)

**视频章节**　00:00 日报问题 · 00:25 零值与故障 · 01:06 从 SQL 制作 · 02:03 两种协议接入

**给日报写一句结论。** 2026 年 12 月 16 日，D06 和 D04 各有几个延期项目？能把两个部门合在一起报 0 吗？

前两步是五分钟体验的目标，安装下载另计。后面的 SQL 和客户端实验可任选。全程只用合成数据，无需模型、外部账号或 Docker。

<a id="使用已下载的安装包"></a>

## 直接试用发布版

从 [v0.2.0a1 预发布页](https://github.com/kufeng76/datumpact/releases/tag/v0.2.0a1)可下载 wheel 或直接执行以下命令。在新的可写目录中执行，首次需下载依赖。使用 macOS 或 Linux、Python 3.11+ 和 uv。

```sh
uvx --from https://github.com/kufeng76/datumpact/releases/download/v0.2.0a1/datumpact_runtime-0.2.0a1-py3-none-any.whl datumpact-runtime demo
uvx --from https://github.com/kufeng76/datumpact/releases/download/v0.2.0a1/datumpact_runtime-0.2.0a1-py3-none-any.whl datumpact-runtime console
```

浏览器选择 D06，运行查询后模拟清单缺失。按 Ctrl+C 退出。工作区默认在启动目录的 `var/console`，保留需要的草案再清理。安装版可从「接入示例」复制验证命令，在原启动目录执行。下方含 `tools/` 的命令只适用于完整源码。

已有 `datumpact_runtime-0.2.0a2-py3-none-any.whl` 时，见[本地文件安装](commands.zh-CN.md)。已完成安装版体验可跳过源码安装。源码版登录页和顶栏可切换英文。

## 1. 看两个真实返回

准备 macOS 或 Linux、Git、Python 3.11+、[uv](https://docs.astral.sh/uv/)。已经在源码根目录就跳过前两行。首次同步需要包索引或依赖缓存。

```sh
git clone https://github.com/kufeng76/datumpact.git
cd datumpact
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr demo
```

终端默认显示表格。找到 D06 和 D04，注意 `0` 和 `-` 的区别。管道输出默认保留 JSON。单产品调用始终返回 JSON。用以下命令查看完整响应，并对照原始 SQL。

```sh
PYTHONPATH=src .venv/bin/python -m dpr demo --format json
.venv/bin/python tools/tour/compare.py
```

对照实验只读取内置模拟数据。D03 的 SQL 返回 1，但应到两条，只到一条。只能引用 Verified 列的结果。下面摘录 D06 和 D04 的 JSON。

![有依据的零与缺少清单](media/zero.zh-CN.svg)

```json
{"scenario":"D06","status":"OK","data":{"overdue_count":0}}
```

```json
{"scenario":"D04","status":"NOT_READY","stage":"manifest"}
```

**日报可以写「D06 延期 0 项，D04 等待上游确认，合计暂缺」。** [模拟上游清单](../examples/project-overdue/tests/fixture.sql)中 D06 已就绪，应到 0 条，核对通过。D04 没有清单。程序应先检查 `status`，仅在 `OK` 时读取 `data`。

| 范围 | 预期 | 处理 |
|---|---|---|
| D01、D06 | `OK`，2 项、0 项 | 可报告对应范围的数字 |
| D04 | `NOT_READY` | 等待清单发布 |
| D03 | `CHECK_FAILED`，规则 `reconcile` | 核对实到与应到，记录追踪 ID |
| S001、S009 | 3 车次、`FORBIDDEN` | 后者超出当前授权，不能推断车次 |

## 2. 亲手让一个数字消失

```sh
PYTHONPATH=src .venv/bin/python -m dpr console
```

控制台默认在 `127.0.0.1:8787` 打开。使用本次试用的新目录，保留终端运行。

![查询工作台的范围、模拟场景、结果与检查证据](images/console.png)

1. 选「部门延期项目」，日期保持 2026-12-16。D01 是 2。切换到 D06，点「运行查询」，查看 0 和核查证据。
2. 保持 D06，点「清单缺失」再运行。确认出现 `NOT_READY`，指标不再显示。点「恢复正常」重新得到 0。
3. 切到 D01，点「对账不符」再运行。找到 `reconcile`。恢复后得到 2。模拟只影响本次沙箱数据。

到这里就能判断项目是否适用。如果上游只有一张业务表，没有独立的发布或对账依据，需要先补齐这一环。

## 选做 A · 让已有 SQL 变成一个产品

![向导中的收费站查询和表结构](media/wizard.png)

1. 点击「新建数据产品」→「收费站通行量」。保留默认 `sandbox.volume`。查看[单表查询](../examples/station-volume/query.sql)和[表结构](../examples/wizard/station/schema.sql)，点「解析 SQL」。
2. 对照[样本](../examples/wizard/station/rows.csv)与[独立清单](../examples/wizard/station/manifest.csv)。文件中有 4 条事件，S001 应到 3 条，另外 1 条属于 S002。保留预填值，点「确认字段映射」。
3. 检查唯一键、就绪状态、日期和站点。按本例独立预期填 `3`，确认口径后点「验证并试跑」。预期 3 车次。可以导出五文件草案。
4. 想复现视频里的接入操作，在本机核对这个合成示例，点「审核发布」，勾选已审核后「确认发布」。此操作会在当前工作区保存该版本。已发布同名同版本时直接使用现有演示版本或换全新试用目录。

<a id="clients"></a>

## 选做 B · 通过 REST 和 MCP 验证

[独立 REST 与 MCP 客户端、Codex 和 OpenCode](clients.zh-CN.md)。同步后在源码根目录任选一条。

```sh
.venv/bin/python tools/client.py rest
.venv/bin/python tools/client.py mcp
```

**无需制作产品的路线**。在仓库根目录另开终端运行。脚本使用独立临时宿主和两个真实客户端，退出时自动清理。

```sh
uv run --offline --locked --no-dev python tools/demo_m2.py
```

看到 `PASS M2 REST + MCP 6/6` 表示两种协议对六个内置场景的判断一致。该测试不涉及第三方模型。

**验证订单或自己的 SQL**　请使用「接入示例」中的「复制验证命令」。见[当前产品验证](version-reuse.zh-CN.md)。

**仅验证收费站示例 sandbox.volume**　保持控制台运行，从另一个终端进入同一源码目录。

```sh
.venv/bin/python tools/tour/query.py
```

[查看客户端源码](../src/dpr/cli/verify.py)。脚本从默认工作区读取消费令牌，通过 HTTP 和 MCP 标准输入输出调用同一个 `sandbox.volume`。各自应返回 `OK` 和 `vehicle_count = 3`。如使用自定义工作区或端口，按顺序追加目录和端口参数。

默认脚本比较两个协议的业务结果和版本。按[向导](05-M3.md)升级到 1.1.0 并排除 E001 后，两边都将返回 2。需要独立断言业务预期时运行 `.venv/bin/python tools/tour/query.py --expect 2`。回滚到 1.0.0 后用 `--expect 3`。

要接自己的应用，打开该产品的「接入示例」，复制 REST 命令。源码版会填入当前工作区。接 Agent 时，以默认目录为例，让 stdio 客户端在仓库根目录启动 `.venv/bin/python -m dpr --home var/console mcp`，设置 `PYTHONPATH=src`，通过进程环境从 `var/console/consumer.key` 注入 `DPR_TOKEN`。初始化后用 `search_products` 检索、`describe_product` 看参数，再调用 `query_product`。不要把令牌、管理密钥或启动链接发给模型。

## 选做 C · 观察真实 Agent

[在线播放实录](https://kufeng76.github.io/datumpact/?lang=zh#agent) · [下载 MP4](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/agent.mp4)

本机已运行 Ollama 并安装支持工具调用的本地模型时，可以执行 `.venv/bin/python tools/tour/agent.py --model qwen3.8:27b`。脚本创建独立临时宿主，仅向本机模型提供合成样例。检查工具轨迹中是否出现产品发现、参数说明、D06 的 0 和 D04 的未就绪，再确认最终回答没有编造合计。不同模型表现会变化。前面的步骤均不需要模型。

## 排错与退出

- 找不到 `dpr` 时检查工作目录、同步结果和 `PYTHONPATH=src`。命令使用源码方式运行。
- 浏览器未打开或端口占用时，运行 `PYTHONPATH=src .venv/bin/python -m dpr console --no-open --port 0`。打开终端显示的本机地址，在本机输入 `key_file` 指向的文件内容。
- 查不到新产品时，确认已发布、工作区和端口匹配。自动演示使用自己的临时目录。
- Ctrl+C 停止控制台，关闭标签页和独立客户端。按需保留草案。只清理本次新建且不再需要的 `var/console` 和 `.venv`。工作区包含密钥和已发布版本。

[本机命令](commands.zh-CN.md) · [向导限制](05-M3.md) · [协议对照](04-M2.md) · [录屏维护](../tools/tour/README.md)
