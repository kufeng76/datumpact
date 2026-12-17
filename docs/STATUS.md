# DatumPact Runtime · 交付记录

## M0 · 历史基线

开发版本 `0.1.0.dev0`。原始两个产品包、两份 Bitol Schema、上游许可证及 `tools/check.py` 逐字节保留。新增开源协作材料、自动检查、库存变体与首轮任务书。`src/dpr` 仅有包入口。

| 已执行的本地验证 | 结果 |
|---|---|
| Linux 和 uv 0.13.15，分别使用 Python 3.11.18、3.12.16、3.13.5 | 各自独立虚拟环境，锁文件同步成功 |
| `uv run --offline --locked python tools/ci.py` | 三个版本均通过 24 个参考用例和 5 个工程测试，输出 M0 ONLY |
| `uv run --offline --locked python -m tests.portability` | 库存变体参考行为 3/3，覆盖 1、5、对账失败。此项已包含在 5 个工程测试内 |
| `uv run --locked python tools/ci.py --m1` | 正确返回非零，正式适配器尚未实现。M0 不构成 M1 验收 |

见[原始参考运行输出](baseline.txt)。24 项由部门延期项目 15 例和收费站通行量 9 例组成。两套产品共 6 份标准描述文件。测试时间由宿主固定，所有数据均为合成样例。

GitHub Actions 工作流已通过 actionlint 本地静态检查。

M0 原记录中 GitHub 托管 CI、macOS、企业 AI 大脑、MySQL 与 Doris 都尚未运行。未发布仓库、包、版本或服务。公开前事项见[维护者手册](releasing.md)。

## M1 · 2026-12-17 本机验收通过

M1 本地评审草稿另存 · [任务书](../CODEX-START.md) · [验收原文](02-M1.md)

本轮在 Apple Silicon、macOS 26.5、uv 0.11.18、CPython 3.13.12、SQLite 3.50.4 上执行。初始工作区为尚无提交的 main，文件均未跟踪，无远端。未暂存、提交、发布或修改许可。仅使用合成数据。

**开发前实测**。沙箱初次阻止 uv 访问默认缓存，获准使用后执行 `uv sync --locked` 成功。uv 自动重建了损坏的解释器缓存条目。`uv run --locked python tools/ci.py` 返回 0，参考 24/24、6 份标准文件、5 项工程测试通过，显示 `M0 ONLY`。首次 `uv run --locked python tools/ci.py --m1` 返回 1，提示缺少 `src/dpr/acceptance.py`。原有库存变体已复用，原测试中没有 WAL 并发用例。

**完成范围**。DP-01 编译本地绑定与契约。DP-02 加入授权、上海业务日、单请求预算和 SQLite 快照。DP-03 执行清单、质量规则、日期与输出契约，返回脱敏追踪。DP-04 将验收接入同一执行器。DP-05 提供离线 CLI。DP-06 固定严格 CI 并复验干净副本。未改动原样例、上游标准、依赖、参考程序或原有测试。

### 验收证据

下表中的 Python 命令在项目根目录执行，先运行 `uv sync --locked` 和 `export PYTHONPATH=src`。为适配本机沙箱，已同步环境的后续运行可用 `export UV_CACHE_DIR="$PWD/.venv/uv-cache"`。

| 编号 | 复现命令 | 本机结果 |
|---|---|---|
| M1-01 | `uv run --locked python tools/check.py` | `TARGET trusted reference only`，24/24，6 份标准文件 |
| M1-02 | `uv run --locked python tools/check.py --runtime` | `TARGET src/dpr`，24/24，6 份标准文件，包括负值故障注入 |
| M1-03 | `uv run --locked python -m dpr demo`、`uv run --locked python -m unittest tests.test_cli -v` | D01=2，D06=0，D04 为 NOT_READY，D03 为 CHECK_FAILED 且 rule=reconcile，S001=3，S009 为 FORBIDDEN。子进程验证 JSON、退出码、错误无 data |
| M1-04 | `uv run --locked python -m tests.portability --runtime` | `PASS inventory 3/3 · src/dpr`。临时生成 inventory.daily_receipts，范围 site_code，状态 CLOSED，分别得到 1、5 和 compareReceipts 检查失败。CLI 另验证临时目录，未开放外部夹具执行 |
| M1-05 | `uv run --locked python -m unittest tests.test_loader -v` | 两套草案编译成功。拒绝错误版本、悬空或重复规则、错误血缘、越界与符号链接、外部引用、写入、多语句、伪范围条件、部分批次对账、错误列名等 |
| M1-06 | `uv run --locked python -m unittest tests.test_snapshot tests.test_executor tests.test_acceptance -v` | 拒绝请求未取连接。清单、标量和结果异常无 data，追踪无身份和原始记录。真实排他锁等待、长 SQL 中断及连接等待均测试，超时后可复用。无效日期 2026-02-30 被阻断 |
| M1-07 | `uv run --locked python -m unittest tests.test_executor.Execution.test_wal_full_request_and_next_request -v` | 文件库确认 WAL。清单读取后、首条质量 SQL 前，第二连接事务提交新流水并更新清单。当前完整请求仍为 3，下次为 4，读事务均结束 |
| M1-08 | `uv run --locked python tools/ci.py --m1` | 本机与全新目录均退出 0。35 个 unittest 通过（含原 5 个），两组 24/24，库存 3/3，两次 VALID，六场景 Demo。双语 README 与 CHANGELOG 已同步 |

### 干净目录复验

项目内新目录仅复制源码与项目材料，排除 .git、.venv、var 和 Python 缓存。使用已有依赖缓存离线安装到独立虚拟环境。以下命令可在这样的副本根目录复现。首次六场景命令墙钟时间 0.656 秒，含异常场景，未计安装时间。两个单产品调用均退出 0，分别为 2 和 3。

```sh
uv sync --locked --offline
export PYTHONPATH=src
time uv run --offline --locked python -m dpr demo
uv run --offline --locked python -m dpr demo project.overdue_count --params '{"day":"2026-12-16","dept":"D01"}'
uv run --offline --locked python -m dpr demo traffic.station_daily_volume --params '{"pass_date":"2026-12-16","station_id":"S001"}'
uv run --offline --locked python tools/ci.py --m1
```

### 限制与下一步

- 限已审核的本地草案。SQL 支持受限的 SELECT 形式，两张表须共享唯一的日期键和字符串范围键。清单与对账须覆盖完整授权批次，对账采用事实行数减独立清单数量。其他 SQL 形式可能在编译时被拒绝。规则通过无法证明上游清单真实独立。
- DATE 在模拟库按 ISO 自然日处理。对非键日期列编译额外的范围内有效性检查。项目样例声明的 validProject 检查单独只能识别空计划日期，新增检查阻止非法非空日期，不修改样例。
- 连接由宿主独占，须无未完成事务，执行期间由内核管理 authorizer 和 progress handler，结束时清除。连接获取方须遵守剩余预算，无法强制打断任意宿主阻塞代码。追踪随结果返回，没有持久化审计存储。
- 未运行托管 Actions、其他 Python 或操作系统上的 M1 矩阵、无缓存冷安装、SLA 或负载测试。未接入真实数据库、客户网络、REST、MCP、模型或发布系统。下一步先人工评审本地差异与 SQL 支持边界，后续按路线图另行安排跨平台验证与 M2。

## M2 · 2026-12-17 源码预览 v0.1.0a1

### M1 独立复核

由 Codex 在本地重新检查代码和运行入口，未经过独立人工审计。开始时参考 24/24，工作区已有的 test_review.py 使 40 个测试出现 8 个失败子项。补充数值类型转换和含非字符串授权列表的用例后复现 10 个失败子项。修复 SQLite 范围比较、隐式表读取、输入值类型和身份检查后，M1 严格验收 42 个测试通过。保留全部原断言、样例和参考程序。新增 M2 测试后共 61 项。

### 本机实测

Apple Silicon、macOS 26.5、uv 0.11.18，分别新建 CPython 3.11.14、3.12.12、3.13.12 环境，SQLite 均为 3.50.4。三组严格验收均退出 0。复现时在项目根目录执行下列命令。

```sh
for ver in 3.11 3.12 3.13; do
  export UV_PROJECT_ENVIRONMENT="$PWD/var/env-$ver"
  uv sync --locked --python "$ver" || exit 1
  uv run --offline --locked python tools/ci.py --m2 || exit 1
done
unset UV_PROJECT_ENVIRONMENT
```

| 任务 | 结果 |
|---|---|
| DP-09、10 | 目录和 ZIP 经同一验证路径，同内容同摘要。重复成员、链接、越界、混合生命周期、过大或过深输入、无界模式和同版异内容被拒绝 |
| DP-11 | 草案仅试运行。失败试跑、未审批、摘要不符、绑定变化和表结构缺失无法激活。停用、兼容回滚与重启恢复通过 |
| DP-12、13 | 真实回环 HTTP 与 MCP SDK stdio 会话，授权搜索、说明与血缘、范围健康和查询通过。未授权发现不泄露产品存在性 |
| DP-14 | 首次观测 UNKNOWN。移除清单后新查询立即 NOT_READY，重启保留观测。正式查询追踪不保存令牌、SQL、范围原文或指标 |
| DP-15 | 两线程实测切换时在途请求仍为旧版 3，新请求为新版 4。撤销身份后回滚不会恢复授权。两行业协议演示 6/6，包括 D06 确认零、D04 缺失、D03 对账失败、S009 越权 |

三组均输出两次 `PASS 24/24 · 6 official-schema checks`、`Ran 61 tests`、`PASS inventory 3/3 · src/dpr`、`PASS M2 REST + MCP 6/6` 和 `M2 automated checks passed.`。工作流保留显式 `--m1`，另运行双协议脚本，两步覆盖 `--m2`。

### 范围和后续

见[本机操作与限制](04-M2.md)。M2 仅验证合成数据和受信本地部署。依赖新增 MCP SDK、Starlette 和 Uvicorn。模拟审批不代表真实业务审核。未验证客户数据库、企业授权、公网、跨主机、Windows、长期运行和吞吐量。当前没有自动审计清理或生产升级工具。GitHub 托管结果以对应提交的 Actions 记录为准。下一阶段可按 M3 验证首次制作产品的时间与可操作性。

## M2 交付后复核 · 2026-12-17

Codex 重新审查本地消费者、部署、健康索引与 CLI 解码。未进行第三方人工审计。起始提交 e683af9 在 `uv sync --locked`、`uv run --locked python tools/ci.py`、`uv run --locked python tools/ci.py --m2` 下通过 61 项测试。新增 tests.test_m2_review 三项均先失败。修复后按授权先过滤产品再检查绑定，健康索引加入绑定摘要，CLI 对重复参数拒绝请求。切换到新绑定或升级后，旧健康观测不再命中，首次查询前为 UNKNOWN。复跑 M2 得 64 项通过、参考和正式各 24/24、库存 3/3、双协议 6/6。仅本机合成数据。

## M3 · 2026-12-17 源码预览 v0.1.0a2

交付本机控制台、四步制作向导和 Chromium 验收。使用 [M3 指南](05-M3.md) 复现。沿用 M1 样例、库存变体、WAL 快照与 M2 双协议验收。工作流保留显式 --m1，再运行原双协议演示与浏览器测试。

### 本机验证

Apple Silicon，macOS 26.5，uv 0.11.18，SQLite 3.50.4，Playwright 1.66.0。默认入口及单独的 --m1、--m2 均通过 74 项测试。

```sh
uv sync --locked
uv run --locked python tools/ci.py
uv run --locked python tools/ci.py --m1
uv run --locked python tools/ci.py --m2
uv run --locked playwright install chromium --only-shell
for ver in 3.11 3.12 3.13; do
  export UV_PROJECT_ENVIRONMENT="$PWD/var/env-$ver"
  uv sync --locked --python "$ver" && uv run --offline --locked python tools/ci.py --m3 || exit 1
done
unset UV_PROJECT_ENVIRONMENT
```

| CPython | 参考 / 正式 | 单元及集成 | 库存 | REST + MCP | Chromium | 启动至首次结果 | 提交 SQL 至成功试跑 |
|---|---|---|---|---|---|---|---|
| 3.11.14 | 各 24/24 | 74 通过 | 3/3 | 6/6 | 通过 | 2.67 秒 | 0.39 秒 |
| 3.12.12 | 各 24/24 | 74 通过 | 3/3 | 6/6 | 通过 | 2.65 秒 | 0.37 秒 |
| 3.13.12 | 各 24/24 | 74 通过 | 3/3 | 6/6 | 通过 | 2.66 秒 | 0.37 秒 |

另从暂存树导出全新目录，用单调时钟计时。Python 3.13.12 首次创建虚拟环境并执行 `uv sync --offline --locked --no-dev` 用时 0.118 秒，安装 41 个已缓存依赖。另一次无开发依赖启动验证 HTML 和 D01 查询返回 2。补齐开发依赖再执行 `.venv/bin/python tools/browser_m3.py`，启动至浏览器显示首个已验证结果 3.42 秒，读取 SQL 和 DDL 后从填写标识、提交 SQL、导入样本、验证缺清单拦截到补入清单成功试跑 0.37 秒。计时为单次自动操作，未计网络下载、人工编写 SQL、准备数据与人工审核。

### 结果与边界

- 浏览器实测 D01 正常 2，迟到和缺清单均为 NOT_READY，对账不符 CHECK_FAILED，无指标，恢复为 2。D06 确认 0，S001 为 3。验证切换范围时丢弃在途旧结果，跨标签页版本变化时阻止错配展示。
- 两种模板分别试跑出 2、3。收费站向导读取实际文件，缺独立清单不能发布，补入后导出五文件草案，真实 CLI 返回 VALID。发布 1.0.0 为 3，1.1.0 为 2，回滚后页面与 REST 均为 3。390 像素视口可查询且页面无横向溢出。
- 回归先复现后修复了替换样本沿用旧清单、跨标签旧凭证仍可发布、最终试跑失败污染目录和在途结果错配。发布确认证明绑定表单和部署记录。正常失败回滚注册、配置和新增文件，重试验证通过。
- 只在本机以合成数据验证。控制台使用单管理员、回环端口和独立沙箱。无法验证上传清单来源或抵御恶意本机管理员。断电时不保证文件与目录数据库一致。未覆盖其他浏览器、Windows、企业身份、真实客户网络、MySQL 或 Doris。托管矩阵以对应提交的 Actions 记录为准。
- 下一步按 M4 先在可重建环境验证只读快照、取消与连接回收。当前无生产适配器或生产性能结论。
