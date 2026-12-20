# 本机命令与开发验收

[DatumPact](../README.zh-CN.md)

## 使用已下载的安装包

从 [GitHub Releases](https://github.com/kufeng76/datumpact/releases/tag/v0.2.0a2) 获取 v0.2.0a2 安装包，或在干净源码目录运行 `uv build --wheel` 后从 `dist/` 复制 wheel。在新的可写目录中执行，首次需下载依赖。使用 macOS 或 Linux、Python 3.11+ 和 uv。

```sh
uvx --from ./datumpact_runtime-0.2.0a2-py3-none-any.whl datumpact-runtime demo
uvx --from ./datumpact_runtime-0.2.0a2-py3-none-any.whl datumpact-runtime console
```

浏览器选择 D06，运行查询后模拟清单缺失。按 Ctrl+C 退出。工作区默认在启动目录的 `var/console`，保留需要的草案再清理。安装版可从「接入示例」复制验证命令，在原启动目录执行。下方含 `tools/` 的命令只适用于完整源码。

也可在独立环境安装。wheel 按依赖范围解析，若要复现锁定版本，请用源码和 `uv.lock`。无需从 PyPI 按名称安装。

```sh
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python ./datumpact_runtime-0.2.0a2-py3-none-any.whl
.venv/bin/datumpact-runtime demo
```

## 启动本机控制台

在 macOS 或 Linux 上准备 Python 3.11+、uv 和浏览器。从源码根目录运行

```sh
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr console
```

浏览器会打开 127.0.0.1:8787。可在登录页或顶栏切换中英文。选择部门延期项目或收费站日通行量，模拟批次迟到或清单缺失，查看实际执行的检查，再恢复正常。点击**新建数据产品**，按四步向导录入限定日期与范围的 SQLite COUNT 查询、表结构、样本 CSV 和独立批次清单。可导出 ZIP 草案，也可在试跑成功后审核并发布到本机。缺少清单不能发布。

![工作台与检查证据](images/console.png)

使用 `console --no-open --port 0 --workspace var/console` 可手动访问终端输出的地址，在本机输入所示密钥文件的内容。管理密钥每次启动都会轮换，须与消费令牌分别保管。控制台工作区与 M2 宿主独立。按 Ctrl+C 停止，保存所需草案后，仅删除本次生成的工作区和项目虚拟环境即可卸载。

完整验收 M1 至 M3 需安装开发依赖和 Chromium，首次可能需要下载。

```sh
uv sync --locked
uv run --locked playwright install chromium --only-shell
uv run --offline --locked python tools/ci.py --m3
```

## M4 · 可选的本机数据库集成

本预览版增加 MySQL 8.0.45 InnoDB 与 Apache Doris 2.1.9 的可重建集成环境。请在受信本机 Docker 上按[集成与试点指南](06-M4.md)操作。脚本仅创建临时合成库和随机账号，SQL 端口只绑定回环地址，首次可能下载较大镜像。默认控制台和 SQLite 内核不依赖 Docker 或 PyMySQL。

数据库实验在 Apple Silicon 本机 Docker 上验证，Doris BE 固定为 ARM64 镜像。一次性小样本容器使用较低的映射数启动条件，请先阅读[环境设置与限制](06-M4.md)。不要提供客户数据或凭据。

```sh
uv sync --locked --extra lab
uv run --offline --locked --extra lab python tools/lab_m4.py mysql
uv run --offline --locked --extra lab python tools/lab_m4.py doris
uv run --locked --extra lab playwright install chromium --only-shell
uv run --offline --locked --extra lab python tools/ci.py --m4
```

完整验收先执行 M1 至 M3，再验证 InnoDB 并发提交、服务端取消和会话回收，以及 Doris 单语句计数。Doris 仅支持把事件与独立清单存入同一张保留重复行的表。客户环境与生产部署仍待单独验证。

## 一次运行两种客户端

在仓库根目录使用 macOS 或 Linux、Python 3.11+ 和 uv。首次同步需要依赖缓存或包索引。

```sh
uv sync --locked
uv run --offline --locked python tools/demo_m2.py
uv run --offline --locked python tools/ci.py --m2
```

演示脚本生成一次性令牌，在临时宿主中导入两个合成候选包，模拟审核与激活，再使用真实 HTTP 和 MCP 客户端核对六个结果。看到 `PASS M2 REST + MCP 6/6` 表示两种协议结果一致。脚本退出时清理临时宿主，无需模型或客户网络。

### 本机管理

使用 `PYTHONPATH=src uv run --locked python -m dpr --help` 查看选项。默认宿主目录为 `var/dpr`，可在子命令前加 `--home PATH`。参见[可复制的操作步骤与协议对照表](04-M2.md)。

| 命令 | 用途 |
|---|---|
| `init-demo` | 在全新目录初始化模拟源，预先设置至少 24 个 ASCII 字符的随机 DPR_TOKEN |
| `validate PATH`、`import PATH`、`list` | 校验和导入目录或 ZIP，列出不可覆盖的制品版本与摘要 |
| `trial SHA --params JSON`、`approve SHA`、`activate SHA` | 按摘要试运行、审核和激活。产品与契约均为 active 才可上线 |
| `disable NAME`、`rollback NAME` | 停用或恢复已审核的历史版本 |
| `serve --port 8765`、`mcp` | 在 127.0.0.1 提供 Bearer 认证的 REST，或通过继承 DPR_TOKEN 的 MCP 标准输入输出服务调用 |
| `trace TRACE_ID` | 查看正式查询的状态、耗时与失败规则，不保存原始数据行和指标值 |

请保护宿主目录与凭据。预览版仅面向受信任的本机管理员和已评审 SQL，尚未接入企业身份、外网部署或生产数据源。

## 草案校验与原有 CLI 演示

在仓库根目录使用 Python 3.11+ 和 uv。首次同步需要包索引或已有缓存。同步后可在 `uv run` 后加 `--offline` 离线运行。无需企业账号、模型、Docker 或客户数据。

```sh
uv sync --locked
PYTHONPATH=src uv run --locked python -m dpr validate examples/project-overdue
PYTHONPATH=src uv run --locked python -m dpr validate examples/station-volume
PYTHONPATH=src uv run --locked python -m dpr demo
PYTHONPATH=src uv run --locked python -m dpr demo project.overdue_count --params '{"day":"2026-12-16","dept":"D01"}'
PYTHONPATH=src uv run --locked python -m dpr demo traffic.station_daily_volume --params '{"pass_date":"2026-12-16","station_id":"S001"}'
uv run --locked python tools/ci.py --m1
```

`validate` 用本地固定版 ODPS、ODCS Schema 校验受信任目录并编译绑定，不执行夹具。`demo` 只在隔离内存库运行两份经过摘要核对的内置合成夹具。宿主指定模拟权限，并将上海日期固定为 2026-12-17。

| 样例 | 可以检查什么 |
|---|---|
| [部门延期项目](../examples/project-overdue/tests/cases.yaml) | D01 有 2 项，D06 确认零项，D04 缺清单，D03 对账不符 |
| [收费站日通行量](../examples/station-volume/tests/cases.yaml) | S001 为 3 车次，S002 确认零车次，S009 越权 |

六场景演示在交互终端默认显示表格，管道或重定向时每行输出一条 JSON。可用 `demo --format table` 或 `demo --format json` 指定格式。`.venv/bin/python tools/tour/compare.py` 单独对照五个部门的原始 SQL 与核验结果。六个场景包含预期的拒绝和异常。单产品调用成功退出 0，业务或源端错误退出 1，命令用法或产品包无效退出 2。只有 `OK` 带 `data`。排查时记录 `trace_id`，看 `stage` 与 `rule`。D04 先查上游是否发布清单，D03 再核对应到数与实到数。

严格门禁分别检查 `TARGET trusted reference only` 和 `TARGET src/dpr`，两者均应为 24/24 和 6 份标准文件。另有临时库存产品 3/3、CLI 和 WAL 测试。详见[本机证据与限制](STATUS.md)。

SQL 仅支持共享业务日与范围键的一张事实表和一张独立清单表、范围内的标量检查、数量对账及单个非负整数指标。无法核验的查询形式会拒绝加载。宿主须提供独占的空闲连接。当前不提供不受信任包的导入沙箱。

## 从哪里读起

| 目的 | 入口 |
|---|---|
| 产品范围与两类试点 | [产品定位](01-product.md) · [里程碑](03-roadmap.md) |
| 核心开发 | [M1 验收](02-M1.md) · [首批任务](issues.md) · [协作约定](../AGENTS.md) |
| 产品包与架构 | [DPS 示例](reference/DPS-v0.1-project-overdue.md) · [运行机制](reference/Data-Product-Runtime-v0.1.md) |
| 参与贡献 | [贡献指南](../CONTRIBUTING.md) · [治理规则](../GOVERNANCE.md) · [安全报告](../SECURITY.md) |
| 维护与发布 | [后续提示词](codex-prompts.md) · [发布检查](releasing.md) · [变更记录](../CHANGELOG.md) |

品牌为 DatumPact（数契）。DPR 指 DatumPact Runtime，DPS 指数据产品规范。开发目录 `src/dpr`，CLI 入口 `python -m dpr`。安装 wheel 后可运行 `datumpact-runtime`。仓库采用 [Apache-2.0](../LICENSE)，内置标准文件保留[各自的上游许可](../THIRD_PARTY_NOTICES.md)。
