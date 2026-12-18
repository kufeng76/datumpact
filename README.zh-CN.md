# 数契 · DatumPact

**让 AI Agent 和业务应用复用已有 SQL，数据没到齐时拒绝报数。** 一次定义统计口径、权限和质量规则，通过 REST 与 MCP 交付。

[English](README.md) · [5 分钟体验](docs/quickstart.zh-CN.md) · [在线演示](https://kufeng76.github.io/datumpact/?lang=zh) · [Agent 实录](https://kufeng76.github.io/datumpact/?lang=zh#agent) · [下载 3 分钟演示 MP4](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4) · [Apache-2.0](LICENSE)

**已有业务 SQL？** [先判断能否接入](docs/sql-migration.zh-CN.md) · [估算工时和回收期](https://kufeng76.github.io/datumpact/assess.html?lang=zh) · [看订单 SQL 迁移](https://kufeng76.github.io/datumpact/?lang=zh#migration)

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

已有 SQL 时，点「新建数据产品」→「从已有 SQL 开始」。只填 SQL 和 DDL，点「解析 SQL」完成本机预检。也可点「订单统计示例」直接试跑。[核对范围、清单与工时](docs/sql-migration.zh-CN.md)。

## 从一条 SQL 到两个客户端

![定义指标，核验样本与清单，试跑并审核，再用 REST 和 MCP 查询](docs/media/workflow.zh-CN.svg)

[![播放数契演示](docs/media/cover.svg)](https://kufeng76.github.io/datumpact/?lang=zh)

[核验零值](https://kufeng76.github.io/datumpact/?lang=zh#zero) · [制作产品](https://kufeng76.github.io/datumpact/?lang=zh#build) · [双协议调用](https://kufeng76.github.io/datumpact/?lang=zh#clients) · [真实 Agent 问答](https://kufeng76.github.io/datumpact/?lang=zh#agent)

**两个部门可以合计报零吗？** 本机 Qwen 模型通过 MCP 检索、读取产品说明，再查两个部门，回答「12月16日D06延期项目0个；D04数据暂缺，无法合计。」这是一次合成数据实录。模型按提示遵循返回状态，调用方仍需检查 `status`。

[下载完整录屏](https://github.com/kufeng76/datumpact/raw/refs/heads/main/docs/media/tour.mp4) · [中文字幕](docs/media/tour.zh-CN.srt) · [英文字幕](docs/media/tour.en.srt) · [按图操作并用两种客户端复核](docs/quickstart.zh-CN.md)

## 退款订单不再计入，几个客户端要改 SQL？

日报走 REST，助手走 MCP。把排除退款的条件加在一个产品里，两个客户端保留原请求。重新查询，结果从 3 变成 2，回滚后恢复 3。四条订单始终全部到齐。发布前仍需和消费方确认新口径。

[![发布、升级、回滚时 REST、MCP 和控制台的实际响应摘要](docs/media/versions.gif)](https://kufeng76.github.io/datumpact/?lang=zh#versions)

从源码根目录运行。脚本在临时工作区用合成数据模拟审核，核验三个入口的九次查询。

```sh
uv run --locked --no-dev python tools/tour/lifecycle.py
```

[查看 SQL 改动与手动复验步骤](docs/version-reuse.zh-CN.md) · [观看升级与回滚](https://kufeng76.github.io/datumpact/?lang=zh#versions)

**验证自己发布的产品**　在「接入示例」点「复制验证命令」，保持控制台运行，从同一源码根目录执行。命令带当前产品、参数、版本、输出字段、工作区与端口。升级或回滚后重新复制。以下示例要求先在默认工作区发布[订单 1.0.0](docs/sql-migration.zh-CN.md)。

```sh
.venv/bin/python tools/tour/query.py --product orders.valid_count --params '{"order_date":"2026-12-16","store_id":"S001"}' --version 1.0.0 --field order_count --expect 3
```

只运行 `query.py` 会查询收费站示例 `sandbox.volume`。自动演练使用独立的临时工作区。

## 深入了解

[命令与排错](docs/commands.zh-CN.md) · [SQL 制作向导](docs/05-M3.md) · [REST 与 MCP](docs/04-M2.md) · [产品定位](docs/01-product.md) · [路线图](docs/03-roadmap.md)

[验收记录](docs/STATUS.md) · [参与贡献](CONTRIBUTING.md) · [安全报告](SECURITY.md) · [版本记录](CHANGELOG.md) · [第三方声明](THIRD_PARTY_NOTICES.md)

<details>
<summary>本地开发预览 · Studio、接入示例与工程指令</summary>

**让每一次数据调用，都有契约、有依据、可验证。**

[GitHub](https://github.com/kufeng76/datumpact)　|　[English](README.md)　|　[首轮 Codex 任务](CODEX-START.md)　|　[实施清单](docs/issues.md)　|　[当前状态](docs/STATUS.md)

同一条 SQL 查到 0，可能是当天确实没有延期项目，也可能是项目快照还没传完。数契把业务定义、查询、权限和对账依据一起交付，让应用与 AI 助手能判断这个数字是否可用。

数契是企业现有数据基础设施与 AI Agent、业务应用之间的开源可信数据产品服务层。[长期产品战略规约](docs/PRODUCT_STRATEGY.md)说明产品边界与演进原则。**DatumPact Spec（DPS）** 定义产品包，**DatumPact Runtime（DPR）** 执行授权和质量检查，**DatumPact Studio** 提供产品制作、审核与运营工具。

**v0.1.0a3 · M4 源码预览**　[控制台与 SQL 向导使用指南](docs/05-M3.md)　[验收记录](docs/STATUS.md)　[工程架构与模块边界](docs/09-Architecture.md)

## 先看一次可信查询

在 macOS 或 Linux 上准备 Python 3.11+ 和 uv，从源码根目录运行。首次同步需要依赖缓存或包索引。演示使用合成数据，不需要模型、容器或客户网络。

```sh
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr demo
```

先比较第二、三行。D06 经对账确认是 **0**，D04 缺少清单，**无法确认数量**。只有成功查询才带 `data`。

| 场景 | 应看到的结果 |
|---|---|
| D01 / D06 | `OK`，分别为 2 和 0 个延期项目 |
| D04 / D03 | `NOT_READY` 缺清单 / `CHECK_FAILED` 对账失败，两者都不能报零 |
| S001 / S009 | `OK` 返回 3 车次 / `FORBIDDEN` 拒绝越权查询 |

| 接下来想做什么 | 入口 |
|---|---|
| 用已有 SQL 制作产品 | 运行 `PYTHONPATH=src .venv/bin/python -m dpr console`，按[入库单示例](docs/07-Studio.md)将受限 SQLite COUNT 查询和 DDL 转成草案。独立清单应到 2 条，符合条件的结果为 1 |
| 接入自己的 Agent | 让 stdio 客户端启动 `PYTHONPATH=src .venv/bin/python -m dpr mcp --demo`，按[客户端配置与工具调用](docs/04-M2.md#临时演示宿主)检索、描述和查询，不需要预先建库或配置令牌 |
| 接入 REST | 生成临时 `DPR_TOKEN` 后运行 `PYTHONPATH=src .venv/bin/python -m dpr serve --demo`，按[REST 示例](docs/04-M2.md#用-rest-复核)验证 200 和 409 |

**让 Agent 查自己制作的产品**时，先[在 Studio 试跑并发布入库单](docs/07-Studio.md#从-sql-开始)，再按 [OpenCode 实测配置](docs/04-M2.md#opencode-接入实测)切换到同一工作区。两个 `--demo` 入口各用独立临时宿主，正常退出清理，仅提供内置合成产品。要核对两种协议的六项结果，参见[自动演示](#一次运行两种客户端)。

## Studio 源码预览

从下方控制台进入 **Studio 工作台 → 从 SQL 创建**。输入受限 SQLite COUNT 查询与 DDL，可在提供样本前生成并下载五文件 DPS 草案。支持搜索、保存、重新打开、另存与删除草稿。样本行、清单行和审核状态不随草稿保存。[按入库单示例试用](docs/07-Studio.md)。

每次试跑自动执行九个隔离场景。可另填业务预期值，下载测试报告，定位异常并核对修复建议。发布前可查看口径、SQL、契约和权限差异，退回修改或确认发布。版本管理支持历史对比和审核记录。

**运行监控** 按产品、版本和时间查看正式调用量、成功率、耗时与质量异常。可按规则和追踪 ID 定位问题，逐条确认已查看，并按授权范围读取最近健康观测。[用内置样例排查一次对账失败](docs/07-Studio.md#m63--运行监控与质量运营)。

管理员可在 **成员与权限** 签发、轮换或撤销个人密钥。数据开发提交已试跑的候选，业务审核退回或确认发布，平台运维跟进异常和部署，数据消费限于指定产品及单个授权范围。[本机多角色演练与权限边界](docs/08-Team.md)。

**自然语言辅助** 默认使用离线规则。要试用已安装且仅在本机推理的 Ollama 模型，可在同步依赖后执行下列命令。按需替换模型名。只使用合成需求与表结构。模型生成的建议须核对并明确采用，发布仍需独立清单、成功试跑和人工审核。

```sh
DPR_OLLAMA_MODEL=qwen3.8:27b PYTHONPATH=src .venv/bin/python -m dpr console
```

## 启动本机控制台

在 macOS 或 Linux 上准备 Python 3.11+、uv 和浏览器。从源码根目录运行

```sh
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr console
```

浏览器会打开 127.0.0.1:8787。选择部门延期项目或收费站日通行量，模拟批次迟到或清单缺失，查看实际执行的检查，再恢复正常。点击**新建数据产品**，按四步向导录入限定日期与范围的 SQLite COUNT 查询、表结构、样本 CSV 和独立批次清单。可导出 ZIP 草案，也可在试跑成功后审核并发布到本机。缺少清单不能发布。

![工作台与检查证据](docs/images/console.png)

使用 `console --no-open --port 0 --workspace var/console` 可手动访问终端输出的地址，在本机输入所示密钥文件的内容。管理密钥每次启动都会轮换，须与消费令牌分别保管。控制台工作区与 M2 宿主独立。按 Ctrl+C 停止，保存所需草案后，仅删除本次生成的工作区和项目虚拟环境即可卸载。

验收 M1 至 M3、Studio 和离线助手需安装开发依赖和 Chromium，首次可能需要下载。

```sh
uv sync --locked
uv run --locked playwright install chromium --only-shell
uv run --offline --locked python tools/ci.py --m3
```

可选的本机模型浏览器验收另执行 `DPR_OLLAMA_MODEL=qwen3.8:27b uv run --offline --locked python tools/browser_m3.py --with-model`。

## M4 · 可选的本机数据库集成

本预览版增加 MySQL 8.0.45 InnoDB 与 Apache Doris 2.1.9 的可重建集成环境。请在受信本机 Docker 上按[集成与试点指南](docs/06-M4.md)操作。脚本仅创建临时合成库和随机账号，SQL 端口只绑定回环地址，首次可能下载较大镜像。默认控制台和 SQLite 内核不依赖 Docker 或 PyMySQL。

数据库实验在 Apple Silicon 本机 Docker 上验证，Doris BE 固定为 ARM64 镜像。一次性小样本容器使用较低的映射数启动条件，请先阅读[环境设置与限制](docs/06-M4.md)。不要提供客户数据或凭据。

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

使用 `PYTHONPATH=src uv run --locked python -m dpr --help` 查看选项。默认宿主目录为 `var/dpr`，可在子命令前加 `--home PATH`。参见[可复制的操作步骤与协议对照表](docs/04-M2.md)。

| 命令 | 用途 |
|---|---|
| `init-demo` | 在全新目录初始化模拟源，预先设置至少 24 个 ASCII 字符的随机 DPR_TOKEN |
| `validate PATH`、`import PATH`、`list` | 校验和导入目录或 ZIP，列出不可覆盖的制品版本与摘要 |
| `trial SHA --params JSON`、`approve SHA`、`activate SHA` | 按摘要试运行、审核和激活。产品与契约均为 active 才可上线 |
| `disable NAME`、`rollback NAME` | 停用或恢复已审核的历史版本 |
| `serve --port 8765`、`mcp` | 在 127.0.0.1 提供 Bearer 认证的 REST，或通过继承 DPR_TOKEN 的 MCP 标准输入输出服务调用 |
| `trace TRACE_ID` | 查看正式查询的状态、耗时与失败规则，不保存原始数据行和指标值 |

请保护宿主目录与凭据。预览版仅面向受信任的本机管理员、授权成员和已评审 SQL，尚未接入企业身份、外网部署或生产数据源。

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
| [部门延期项目](examples/project-overdue/tests/cases.yaml) | D01 有 2 项，D06 确认零项，D04 缺清单，D03 对账不符 |
| [收费站日通行量](examples/station-volume/tests/cases.yaml) | S001 为 3 车次，S002 确认零车次，S009 越权 |

默认演示每行输出一条 JSON，六个场景包含预期的拒绝和异常。单产品调用成功退出 0，业务或源端错误退出 1，命令用法或产品包无效退出 2。只有 `OK` 带 `data`。排查时记录 `trace_id`，看 `stage` 与 `rule`。D04 先查上游是否发布清单，D03 再核对应到数与实到数。

严格门禁分别检查 `TARGET trusted reference only` 和 `TARGET src/dpr`，两者均应为 24/24 和 6 份标准文件。另有临时库存产品 3/3、CLI 和 WAL 测试。详见[本机证据与限制](docs/STATUS.md)。

SQL 仅支持共享业务日与范围键的一张事实表和一张独立清单表、范围内的标量检查、数量对账及单个非负整数指标。无法核验的查询形式会拒绝加载。宿主须提供独占的空闲连接。当前不提供不受信任包的导入沙箱。

## 从哪里读起

| 目的 | 入口 |
|---|---|
| 产品范围与两类试点 | [产品定位](docs/01-product.md) · [里程碑](docs/03-roadmap.md) |
| 核心开发 | [M1 验收](docs/02-M1.md) · [首批任务](docs/issues.md) · [协作约定](AGENTS.md) |
| 产品包与架构 | [DPS 示例](docs/reference/DPS-v0.1-project-overdue.md) · [运行机制](docs/reference/Data-Product-Runtime-v0.1.md) |
| 参与贡献 | [贡献指南](CONTRIBUTING.md) · [治理规则](GOVERNANCE.md) · [安全报告](SECURITY.md) |
| 维护与发布 | [后续提示词](docs/codex-prompts.md) · [发布检查](docs/releasing.md) · [变更记录](CHANGELOG.md) |

项目与仓库名为 `datumpact`。Python 包名和 MCP 服务标识沿用 `datumpact-runtime`。开发目录 `src/dpr`，CLI 入口 `python -m dpr`。当前 uv 项目采用源码运行方式，不提供 `pip install datumpact-runtime` 或全局命令。仓库采用 [Apache-2.0](LICENSE)，内置标准文件保留[各自的上游许可](THIRD_PARTY_NOTICES.md)。

</details>
