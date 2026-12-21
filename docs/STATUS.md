# DatumPact · 交付记录

## 2026-12-21 · 社区任务发布与认领规则生效

复核 #2–#11 均无指派、认领留言、关联分支或关联 PR，现有 5 个 PR 均已合并。按维护者授权推送[贡献文档](https://github.com/kufeng76/datumpact/commit/124bbe3e04edc313bc9706d30bd96ff7ef27a586)，关闭 [#2](https://github.com/kufeng76/datumpact/issues/2) 与 [#11](https://github.com/kufeng76/datumpact/issues/11)，保留后者原始 macOS 版本未记录的限制。更新 #3–#10 原帖，发布 [#16](https://github.com/kufeng76/datumpact/issues/16)、[#17](https://github.com/kufeng76/datumpact/issues/17)、[#18](https://github.com/kufeng76/datumpact/issues/18)、[#19](https://github.com/kufeng76/datumpact/issues/19)，同步[首次贡献索引](first-contributions.md)。未实现社区任务。

本地 `uv sync --locked`、`uv run --locked python tools/ci.py` 通过 195 项测试、参考与正式各 24/24、库存变体 3/3。首个提交的 [GitHub Actions](https://github.com/kufeng76/datumpact/actions/runs/50713281725) 四项通过。回读 14 个 Issue 的状态、正文与标签，12 个开放任务均有 community 标签，P1、P2 各 6 项。5 项 good first issue，4 项 help wanted（含保留的 #7）。发布时无认领，未计为外部参与。下一步按[两周安排](community/maintenance.md)跟进留言和评审，独立新手试用另记。

## 2026-12-21 · 社区贡献体验核查（仅本地文档）

基于 `899bd1d` 只读核查 GitHub 全部 10 个开放 Issue、5 个已合并 PR 和本地代码。[清理报告](community/triage.md)逐项列出依据与英文留言，附 5 个 good first issue 和 3 个 help wanted 草稿，建议新建 4 项、更新 4 项。调整双语首页入口、[贡献指南](../CONTRIBUTING.md)、[首次贡献索引](first-contributions.md)与 [Codex 约定](../AGENTS.md)，记录[任务保护及两周运营方案](community/maintenance.md)和[本地 PR 草稿](community/pr.md)。

[实测记录](community/evidence.md)包括英文卡 REST 路线、非法端口初始化工作区、相同的端口与锁错误、搜索参数边界及 11 组 REST/MCP 检索对照。五个仅在标签中的词均无结果。现有语义限定名称和用途，标签检索先讨论可见性。本轮未改运行时、契约、测试或示例，未实现任何待认领功能。

macOS arm64、Python 3.12.12。先运行 `uv sync --locked`、`uv run --locked python tools/ci.py`，再复验 `uv run --locked python tools/ci.py --m2` 与 `uv run --locked python tools/ci.py --m1`。各轮 195 项通过，参考和正式各 24/24，变体 3/3，M2 双协议 6/6。`uv run --locked python -m unittest tests.test_cli` 通过 4 项，`uv run --locked python tools/tour/check_english.py` 通过。临时脚本核对草稿六项字段与相对链接，`git diff --check` 通过。

仅本机合成数据。未重跑第三方模型、真人试用、托管 CI 或客户环境，未修改远端、提交、推送或发布。下一步获授权后先复查认领，处理 #2、#11 的结项及旧帖范围与等待语，再分批开放新任务。#11 的历史系统版本仍待核对。

## 2026-12-20 · v0.2.0a2 Alpha 已预发布

[发布 PR #14](https://github.com/kufeng76/datumpact/pull/14) 合并到 `d7127c4`。[PR 检查](https://github.com/kufeng76/datumpact/actions/runs/50563560669)和[合并后检查](https://github.com/kufeng76/datumpact/actions/runs/50563926624)各 4 项通过，覆盖 Ubuntu 的 Python 3.11–3.13 和 macOS 的 Python 3.12。[GitHub 预发布](https://github.com/kufeng76/datumpact/releases/tag/v0.2.0a2)提供完整源码、wheel 和 [SHA256SUMS](https://github.com/kufeng76/datumpact/releases/download/v0.2.0a2/SHA256SUMS)。

- 从合并提交执行 `git archive`，清单与 290 个跟踪文件一致。解包后运行 `uv sync --locked`、`uv build --wheel` 和 `uv run --offline --locked python tools/check_distribution.py dist/*.whl`。安装包 9 项测试通过。
- 分别用 `uv run --offline --locked python tools/ci.py` 加 `--m1`、`--m2`、`--m3` 复验，另用 `uv run --offline --locked --extra lab python tools/ci.py --m4`。各轮同一组 195 项通过，双协议结果 6/6。隔离容器内 MySQL 8.0.45 和 Doris 2.1.9-rc02 各 20 次查询，均无意外失败。中英文回放通过 375 和 1280 像素宽度检查。
- 在空目录匿名下载三份文件，与上传前的文件逐字节一致。`shasum -a 256 -c SHA256SUMS` 通过，源码重建的 wheel 与下载件一致。用空缓存运行发布页的 `uvx` 演示，通过 6 个判定。中文桌面和英文窄屏 Studio 均验证 D06 从 0 到 `NOT_READY` 时清空旧值，恢复后重查为 0。独立环境中的 `python client.py rest` 和 `python client.py mcp` 均将 D06 与 D04 的合计留为待确认。
- 公开验证通过后再更新主分支中英文首页与快速入门。标签内的首页保留当时已核验的上一版下载入口。链接回归测试先检出旧入口，再核对新版发布页及两条命令的完整地址。

本轮仅为可信本机环境的 Alpha，未上传 PyPI，未在客户环境验收。首批真人试用继续使用 `475c3af`，后续按原计划收集经同意的匿名反馈。上述自动化结果不计入真人试用样本。

## 2026-12-20 · v0.2.0a2 Alpha 发布候选

运行引擎、锁文件、Studio 版本和更新记录已同步到 `0.2.0a2`，依赖版本、DPS、授权范围和业务契约不变。首批试用固定使用 `475c3af`。按[发布手册](releasing.md)在干净副本和合并提交的归档上复验。公开下载通过摘要和安装验证前，首页直链继续指向上一次已验证的 wheel。

基线 `uv run --locked python tools/ci.py` 通过 195 项测试。先更新版本断言，确认旧元数据被拒绝，再同步版本并运行 `uv run --offline --locked python -m unittest discover -s tests -p 'test_distribution.py'`，5 项通过。仅准备 GitHub 预发布，适用范围仍为 macOS 和 Linux 本机合成演示。

## 2026-12-20 · 首轮独立开发者试用准备（本地）

基于已合并的 `475c3af`，按[中英文任务卡](10-First-Trial.md)和[观察者规程](10-Trial-Review.md)准备 3–5 位独立开发者的私邀草稿、分路线材料、空白记录表及 30 天复盘日历。这些材料保留在 Git 排除目录。没有改动运行时、数据契约或公开命令。

- `uv sync --locked` 后运行 `uv run --locked python tools/ci.py`，再以 `uv run --offline --locked python tools/ci.py --m1` 和 `--m2` 复验。各轮同一组 195 项通过，双协议对照 6/6。另运行 `PYTHONPATH=src uv run --offline --locked python tools/browser_m3.py`，通过 Chromium 控制台与 SQL 草案回归。
- 在 macOS 的本地独立源码副本中使用缓存安装。中英文任务对应的 REST、MCP stdio 和 OpenCode 本机模型会话均完成产品检索、说明、两站查询和状态核对。分开核验工具返回与模型措辞。模拟清单缺失时旧值消失，恢复后重新核验。记录表用临时合成输入验证计时、求助、误报和缺证据处理。
- 发送前复跑中英文 MCP 与 REST 任务，双端结果一致，临时服务退出并清除令牌。首批 3 人经维护者审核，已逐一发送邮件并核对 3 条已发送记录。尚未确认送达、参与或记录许可，不能判断独立完成率、真人用时与迁移意愿。征得参与者同意后按路线匿名记录首个卡点，核实本人能否依据查询字段解释合计是否可报。自有 SQL 仅做本地合成重建并独立计时。

## 2026-12-20 · 上线前独立复审（本地候选）

复审基于 `4e72c3f` 的全部工作树差异，含新增文件和未进入分发清单的本地试用、传播草稿。保持战略、开源承诺、DPS、执行器、授权顺序、错误契约及公共入口。以下故障由合成试验复现，不代表已发生外泄或线上事故。

| 风险 | 复现和修复 | 回归证据 |
|---|---|---|
| 源码包混入私有文件 | 本机 Git 排除的 `notes/` 附件出现在 Hatch 源码包。限定构建输入，并在干净检出上核对归档与 Git 跟踪清单。保留显式 `uv build --wheel`，独立执行 `uv build --sdist` | [打包检查](../tools/check_distribution.py)拒绝清单外条目、重复项与链接，检查 wheel 描述和安装资源 |
| 可信交付 | 注入布尔值、负数、缺字段、产品或版本异常，Studio 清空旧指标。独立客户端不再原样打印失败载荷。双端校验拒绝工具错误和 HTTP 跳转，优先使用 MCP 结构化结果，文本回退拒绝重复键 | [客户端负例](../tests/test_external.py)与[英文浏览器检查](../tools/tour/check_english.py) |
| 演示证据 | 修改静态记录后导出会被拒绝。重新采集核对后才创建目录。页面发现记录与场景结论不符时隐藏旧值和示例答复 | [回放测试](../tests/test_replay.py)及浏览器深链、键盘、中英切换、损坏载荷、375 和 1280 宽度 |
| 接入与国际化 | 修复自定义工作区的复制命令仍使用默认目录，用带空格和单引号的路径实测。原默认命令逐行断言移到默认工作区。提示正式查询不继承模拟故障。修复未命名草稿的占位和英文检索，核对界面标签、原始口径及切换无请求 | 中文五会话、英文草稿与发布回滚、双语快速入门、离线演示入口 |

**本机复验**　`uv sync --locked` 与基础检查 187 项通过。新增负例先复现后修复。首次合并构建步骤触发既有显式 wheel 命令断言，拆分后保留原基线。macOS arm64，Python 3.11.14 和 3.13.12 执行 `uv run --offline --locked python tools/ci.py --m1`，各 195 项通过。模块边界单跑 6 项通过。参考与正式各 24/24、Schema 各 6 项、变体 3/3。订单 3 → 2 → 3，入库单 1 → 2 → 1。试用卡 S002 为 HTTP 200 确认零，S005 为 HTTP 409 且无 data。静态站按白名单导出 18 项，本机 HTTP 回放、视频八个章节、卡顿恢复、SQL 评估与媒体检查通过。

**完整候选**　独立副本 Python 3.12.12 执行 `uv run --offline --locked --extra lab python tools/ci.py --m4`，195 项、M2 六场景、M3 中文浏览器与 M4 通过。MySQL 8.0.45 InnoDB 和 Doris 2.1.9 使用本机一次性容器及合成数据。验证清单缺失、写入拒绝、越权、双协议及读会话回收。另验 MySQL 一致快照与超时、Doris 迟到和不安全授权拒绝。未接客户库，未遗留实验容器或网络。三个 Python 版本均独立执行 `tools/tour/check_english.py` 与 `tools/tour/check_replay.py`。

**发行准备**　临时副本用 `uv build --wheel` 和 `uv build --sdist` 分别构建，执行 `uv run --offline --locked python tools/check_distribution.py dist/*.whl dist/*.tar.gz`，归档清单与候选副本一致，仓库外 9 项、双命令、静态资源和双协议通过。另从本机工作树执行 `uv build --out-dir "$out"`，用源码包重建 wheel。归档中 290 个文件与本轮候选一致，另有构建元数据 PKG-INFO。Gitleaks 检查候选文件和静态导出均无告警。保留 Starlette 测试客户端弃用提醒。

**结论与待办**　本地验收通过。尚未提交、推送、部署或发布。保留版本号仅作本地兼容测试。上线前需单独授权并复核目标提交的托管矩阵、独立 Pages 分支及匿名访问。先验双语回放再切换首页直链。正式发包需另定版本、从审核提交重建和核对摘要。未重测第三方模型，尚无独立新手样本。真人试用与推广另行授权。

## 2026-12-20 · 开源体验与接入专项（本地候选）

基于 `4e72c3f`，保留 [长期规约](PRODUCT_STRATEGY.md)、路线、Apache-2.0、第三方声明、DPS、宿主授权与执行器。已发布的 `v0.2.0a1` 仍为中文 Studio。英文切换和新客户端来自本轮源码。合成数据与本机模型的结果单列，未采集真人用时或接入客户环境。

| 阶段 | 已完成与复验 |
|---|---|
| A · 发现 | [分享图](media/social.png)与[可编辑源](media/social.svg)，1280×640，检查 320px 缩略图。只读检查 [main 工作流](https://github.com/kufeng76/datumpact/actions/runs/50249645644)，三个 Ubuntu 任务通过。macOS 未获得 runner，步骤为空，日志 404，注释提示托管容量不足。保留原矩阵 |
| B · 入口 | 双语首页和快速入门先讲订单复用，再对照空批次、缺清单和非零漏报。保留旧链接、安装入口、录屏、SQL 评估、审核与回滚。修正首屏 Studio 链接缺失。wheel 展示使用独立的绝对链接说明 |
| C · 演示 | [双语回放](media/playground.html)可从本机直接打开。[导出与预览](../tools/tour/README.md#rebuild-the-interactive-replay)从临时工作区比对运行时、HTTP 和 stdio。缺清单故障仅在 D06 内置沙箱注入，恢复后重新查询。桌面 1280 和窄屏 375、中英文、键盘、深链和重置通过。普通 HTTP 服务不支持 Range 时章节跳转超时，改用支持字节范围的本地静态服务，八个章节与卡顿恢复通过 |
| D · 安装与接入 | [中英文客户端](clients.zh-CN.md)用单独进程读公开协议。两个独立客户端均给出 D06 确认零、D04 待确认且合计未知、D03 对账失败、D01 为 2。修复 JOIN 只显示通用错误，补充 GROUP BY、SUM 和独立清单准备提示。英文 Studio 从收费站模板到 1.0.0 审核发布、双端 3 车次、版本对比和回滚通过。修复新增语言按钮引起的 390px 中文团队页标题溢出，复验五个会话 |
| E · 试用 | [中文](10-First-Trial.md)和[英文](10-First-Trial.en.md)任务卡用同一套命令，答案另放[观察表](10-Trial-Review.md)。逐段复跑 REST 命令并清理，S002 与 S005 分别 HTTP 200 和 409。双协议检查相同，越权拒绝。反馈自愿，不增加遥测 |

**本机验收**　macOS arm64，uv 0.11.18。首次 `uv sync --locked` 后执行 `uv run --locked python tools/ci.py` 与显式 `--m1`，另从干净 HEAD 导出复验 `--m2`，基线 172 项。以下结果按本轮本地差异记录。

- 基础、M1、M2、M3 各 186 项通过。补充后端提示翻译检查后，独立源码副本执行 `uv run --offline --locked python tools/ci.py --m3`，Python 3.13.12 和 3.12.12 各 187 项通过，另在 Python 3.11.14 执行显式 `--m1`，187 项通过。3.12 与 3.13 均另跑英文 Studio 和双语静态回放。参考、正式各 24/24 和 6 套 Schema 校验，库存变体 3/3，REST 与 MCP 6/6。M1-01 至 M1-08 保留 CLI、错误包、先授权、失败无 data、超时回收、WAL 同快照与全新安装检查。`PYTHONPATH=src uv run --locked python -m unittest tests.test_modules` 通过 6 项。
- `uv run --locked --no-dev python tools/tour/lifecycle.py` 订单三端 3 → 2 → 3。复用 `tools/tour/record_studio.py` 的快速演练函数，在临时工作区运行，不覆盖既有录像，入库单消费成员、REST、MCP 均为 1 → 2 → 1。两个案例均复用原请求。
- `tools/tour/check.py`、`check_player.py`、`check_assess.py`、`check_replay.py`、`check_english.py` 通过。静态目录按白名单导出 18 项，含 .nojekyll。与只读核对的 Pages 来源 `codex/demo-site` 根目录 `23b8dc3` 比较，仅 index.html 更新，新增 playground.html、records.js。
- 公开 wheel SHA-256 为 `bd5be48af9250a0986f6f3c1139e27e729f3c4b400fe4ae55ba64c2bb08bd334`，与发布清单一致。从空目录使用首页 `uvx --from` 地址，六场景及浏览器 0 → NOT_READY → 0 通过。`uv build --wheel --out-dir "$out"` 构建到全新临时目录，确认唯一 wheel 后执行 `uv run --locked python tools/check_distribution.py "$wheel"`，仓库外 9 项、双入口、资源、独立客户端和两种 stdio 配置通过。本地构建沿用包版本，仅供验收。
- Codex CLI 0.177.3、OpenCode 2.5.1 分别使用本机 Ollama 与 qwen3.8:27b。Codex 首次非交互授权取消，隔离试用配置限定三项演示工具后通过。两者均检索一次、描述一次、查询两次。原始工具返回 D06 OK 0、D04 NOT_READY 无 data，最终回答均引用 1.0.0 并拒绝合计。Codex 追加站点测试，S009 为 FORBIDDEN，无 data，模型停止访问。模型回答和工具响应分开验收。

**交付检查**　Gitleaks 8.30.1 分别扫描可审阅源码副本和静态导出，均无告警。检查改动文档本地链接与锚点、JS 语法、`git diff --check` 和未跟踪文件。长期规约、路线、许可和验收基线原文未变。

**限制与下一步**　未更改远端、发布、外发或重跑 M4。未测 Claude Code、Cursor。保留既有 Starlette 测试客户端弃用提醒。静态站需先部署再切换默认分支入口。待单独授权后复验托管矩阵、设置展示信息和核查索引，按两条路线分别观察独立新手的完成率与卡点。十分钟首次接入和三十分钟 SQL 试跑仍为目标。

## 2026-12-18 · [v0.2.0a1 已预发布](https://github.com/kufeng76/datumpact/releases/tag/v0.2.0a1)

[PR #1](https://github.com/kufeng76/datumpact/pull/1) 合并到 `401bcdd` 后独立导出、解包和构建。该提交与审核后的 `5b4ff20` 文件树一致。CPU 架构为 Apple Silicon，本机 Python 3.13.12。版本为可信本机 Alpha，未发布到 PyPI，未连接客户环境。

| 复验 | 实际结果 |
|---|---|
| `uv sync --locked`、`uv run --locked python tools/ci.py` 及显式 `--m1`、`--m2`、`--m3`、`--m4` | 修正后 172 项通过，参考及正式内核各 24/24 和 6 份 Schema 检查，库存 3/3，REST 与 MCP 6/6。浏览器通过 SQL 双入口、修复、审核、回滚、监控及五个独立会话。合并前后 [PR 检查](https://github.com/kufeng76/datumpact/actions/runs/50247474829) 和 [主分支检查](https://github.com/kufeng76/datumpact/actions/runs/50248056119) 均为 Ubuntu Python 3.11、3.12、3.13 和 macOS Python 3.12 四项全绿 |
| 从合并提交的归档执行 `uv run --offline --locked --extra lab python tools/ci.py --m4` | 本机 Docker 合成实验，MySQL 8.0.45 InnoDB 一致快照、超时取消与回收通过，Doris 2.1.9 单语句对账和不安全授权拒绝通过。分别执行 20 次测量，意外失败均为 0，P95 为 36.96 ms 和 64.37 ms。该小样本不代表生产性能 |
| `uv build --wheel`、`uv run --locked python tools/check_distribution.py`、`shasum -a 256 -c SHA256SUMS` | 273 个跟踪文件、103 个包内文件和许可逐项核验。Gitleaks 扫描无告警。候选与最终 wheel 完全一致。公开后匿名重新下载三个附件，摘要匹配。解包运行 `uv sync --locked --no-dev`、两种 Demo 命令、compare 和 lifecycle，三端 3 → 2 → 3 |
| 双语首页的 `uvx --from` 公开地址与本地 wheel | 空缓存运行、六个决策和浏览器 D06 的 0 → 未就绪 → 0 通过。使用含空格与单引号的工作区复制命令，两个客户端均为 0。另验安装到其他项目 src 时忽略宿主的同名资源，包内缺 Schema 时拒绝查询 |
| `tools/tour/agent.py --model qwen3.8:27b`、`tools/browser_m3.py --with-model` | 修正版候选归档用本机 Ollama 实测，Agent 区分 D06 与 D04 并拒绝合计，建议、独立预期、明确修复和重试通过。运行核心仍不需要模型 |
| [Pages 发布](https://github.com/kufeng76/datumpact/actions/runs/50248835387)与[贡献入口](first-contributions.md) | 演示站只更新 index.html。公开 HTML 与本机一致。逐个比对 10 项公开任务的内容、状态和标签，6 项标为 good first issue。新增试用反馈模板 |

下一步用[任务卡](10-First-Trial.md)和[观察表](10-Trial-Review.md)安排 3 位独立新手试用。自动化、模型演练及下载等待时间均不计作真实用户用时。

## 2026-12-18 · 0.2.0a1 安装包与开源试用准备

从 `92dd717` 的独立目录建立基线。公开命令沿用 `python -m dpr`，增加 `datumpact-runtime`。wheel 带固定 Schema、上游许可、合成产品和向导必需样本。控制台管理员可以用安装环境核验两个客户端。中英文首页和演示站增加试用与贡献入口。[首批任务](first-contributions.md)共 10 项，[试用观察表](10-Trial-Review.md)沿用原计时要求。

| 验证环节 | 已取得的证据 |
|---|---|
| `uv sync --locked`，`uv run --locked python tools/ci.py` | 基线 165 项通过。原 wheel 缺少命令入口，原加载器未拒绝被改动的本地标准。补测试后复现并修正 |
| `uv build --wheel`，`uv run --locked python tools/check_distribution.py` | 在源码外新环境中通过 9 项控制台及协议测试。用同名无效资源隔离检查，表格及 JSON 六个场景、页面资源、实际 HTTP 和 stdio MCP 均通过。额外通过本机 uvx 启动、含空格及单引号工作区、浏览器复制命令验证 0 → 未就绪 → 0 |
| 初版候选 `d68d7ca`，显式 `--m1`、`--m2`、`--m3` 及 `uv run --offline --locked --extra lab python tools/ci.py --m4` | 170 项通过，参考和运行时各 24/24，库存变体 3/3，双协议 6/6，Chromium 桌面与移动视口通过。独立解包再验 M4，MySQL 8.0.45 InnoDB、Doris 2.1.9 本机 Docker 各 20 次合成查询均无意外失败 |
| `tools/tour/` 下 compare、lifecycle、check、check_player 和 check_assess | 5 部门原始值对照，发布升级回滚三端 3 → 2 → 3，5 段视频、8 份字幕、2 张动图、桌面和窄屏各 8 章节及成本评估通过 |
| 审查修正 `b08c350` | 重现安装到另一项目 src 目录时路径误判，改用源码专属标记。重现 MCP 布尔或浮点零被当成整数，改为双端严格核对。修复发布示例失败后继续执行。更新后的 `uv run --locked python tools/ci.py` 共 172 项通过 |

本记录区分初版候选与修正提交。最终归档、托管检查和下载安装按[发布手册](releasing.md)另行复验。演练只用合成数据，未连接客户环境。独立新手试用与实际接入成本仍待采集。

## 2026-12-18 · 从已有 SQL 到 Studio 团队审核

[中文实操](studio-tour.zh-CN.md)与[英文实操](studio-tour.md)共用一份合成入库单。两个 SQL 入口统一建议和清单状态提示。辅助修正保留输出别名与请求参数，涉及日期列或范围列变化时停止修正。试跑及审核分别展示契约测试、独立预期和当前样本。支持带意见退回、作者打开同一修订及消费端版本变化后重查。首页直接链接团队演练。更新控制台截图、零值演示、订单迁移、升级回滚和配套动图，增加 Studio 实录及中英文字幕。保留 Agent 实录。

| 本机验证 | 实测结果 |
|---|---|
| `uv sync --locked`、`uv run --locked python tools/ci.py`，随后运行 `--m1` 和 `--m3` | 先复现双入口差异、辅助替换接口和缺少审核反馈等问题。修正后参考和运行时各通过 24/24，165 项测试通过，M2 两种协议各 6 个场景、Chromium 桌面及移动视口通过。旧库按需增加审核字段 |
| 从暂存内容导出独立目录，空依赖缓存 `uv sync --locked --no-dev` | macOS、Python 3.13.12，已安装 Git、uv、Chrome。实测同步 37.86 秒，受网络影响。按首页运行 `dpr demo`、`tools/tour/compare.py`、`tools/demo_m2.py` 及 `tools/tour/lifecycle.py` |
| 从已有 SQL 手工填写路径，Chrome 自动操作 | D06 从 0 到未就绪再恢复。订单缺清单、少到均拦截。原请求在控制台、REST、MCP 为 3 → 2 → 3，旧版验证命令能识别版本变化。另用合成工单验证 UPPER 定位、BR021 越权与映射，双协议均返回 1 |
| `tools/browser_m3.py --with-model`、`tools/tour/record_studio.py` 和独立五会话演练 | 用实操文档里的 DDL、SQL、CSV 和命令复验。九项通过时漏筛为 2，独立预期 1 拦截。离线修正后保留原字段及参数。带意见退回、补证重提、批准授权。消费成员和两种协议在发布、待审、批准和回滚时分别为 1、1、2、1 |
| 本机 Ollama `qwen3.8:27b`、`tools/tour/agent.py` 和 [OpenCode](04-M2.md#opencode-接入实测) | 辅助生成、修正和重试通过。Agent 区分 D06 的零和 D04 的未就绪。OpenCode 在回滚后的工作区实际调用检索、说明和三次查询，S001 为 1，S002 未就绪，S009 无权限 |
| `tools/tour/check.py`、`tools/tour/check_player.py`、`tools/tour/check_assess.py` | 核对中英文实操与样例一致，5 段 MP4、8 份字幕、2 张 GIF。桌面和手机宽度各验证 8 个章节，播放恢复和接入成本计算通过 |

演练使用本机合成数据和独立会话，未连接客户库，未重跑可选 MySQL / Doris 实验。模型输出和下载时间可能变化。控制台成员授权不传递到宿主消费令牌。自动化试用无法代替独立新用户的理解和耗时反馈。下一步按[首次试用任务卡](10-First-Trial.md)观察新用户能否解释为什么九项通过仍需独立预期。

## 2026-12-18 · Studio、团队协作与 SQL 首次试用合并验收

将工作区 115 个文件以 `fe48ac2` 独立提交，合入已发布的 `86a3e93`。保留[模块划分](09-Architecture.md)、[工作台](07-Studio.md)、[团队权限](08-Team.md)和[已有 SQL 试用](sql-migration.zh-CN.md)。预检及模拟编码映射迁入制作模块，保留原有导入。新开发者可以编辑合成样本，操作不会扩大查询授权。其他成员角色不能调用映射接口。

| 验收 | 本机结果 |
|---|---|
| `uv sync --locked`、`uv run --locked python tools/ci.py` | 合并前基线 152 项通过。合并时重现 SQL 预检、正常中断和开发者样本入口的失败，迁入对应模块后通过 |
| `uv run --locked python tools/ci.py --m1`、`uv run --offline --locked python tools/ci.py --m3` | 合并后 162 项通过，参考和正式内核各 24/24 与 6 项标准检查，库存变体 3/3，REST 与 MCP 6/6。Chromium 通过草稿、预检、编码映射、版本审核、运行监控和五会话协作。修复新增产品抢占默认入口与 Studio 字段摘要丢失 |
| `DPR_OLLAMA_MODEL=qwen3.8:27b uv run --offline --locked python tools/browser_m3.py --with-model` | 本机模型建议、缺清单拦截、显式修正、保留证据复验、审核上线和 REST 查询通过 |
| 独立目录运行 `tools/tour/lifecycle.py`、`tools/tour/check.py`、`tools/tour/record_orders.py --quick` 及 Chrome 试用 | 三端 3 → 2 → 3，订单与自拟工单复制命令核验通过，双语资料与两段订单录制流程通过。Gitleaks 检查原始文件及合并差异均无告警 |

本次为 GitHub 源码更新，沿用现有版本号。只使用本机合成数据，未运行可选 MySQL / Doris 容器实验，未连接客户环境。下一步按[独立试用任务卡](10-First-Trial.md)收集首次用户反馈。

## 2026-12-18 · 已有业务 SQL 首次试用 P0 与 P1

从公开主分支 `c4873ba` 的独立目录验证发布内容。中英文首页和[接入指南](sql-migration.zh-CN.md)补充两条入口、预检截图、成本分项与临界值。[版本演练](version-reuse.zh-CN.md)可直接复制当前产品的双协议核验命令。重新录制订单迁移、版本切换，更新动图和中英文字幕。没有增加依赖、扩大运行时 SQL 支持范围或变更软件版本。

| 复验过程 | 实际结果 |
|---|---|
| 独立候选目录，空缓存 `uv sync --locked --no-dev`，macOS / Python 3.13.12 | 同步 6.27 秒。已安装 Git、uv、Python 和 Chrome。运行 `PYTHONPATH=src .venv/bin/python -m dpr demo`、`.venv/bin/python tools/tour/compare.py` 和 `uv run --locked --offline --no-dev python tools/demo_m2.py`，六种决策、五部门对照与 REST / MCP 6/6 通过 |
| 通过 Chrome 操作新工作区的控制台并把复制的命令原样交给 zsh | D06 为 0，缺失清单时拒报，恢复后为 0。预填订单的清单留空为 NOT_READY，应到数改成 3 为 CHECK_FAILED，两者均不可发布。恢复后两端返回 3。排除退款草案为 2 时两端仍为 3。发布后旧命令提示版本不符并退出 1，新命令返回 2，回滚后原命令再次返回 3。Ctrl+C 正常退出 |
| 从空白向导输入另一条合成工单 SQL、DDL，未提供样本 | 预检指出第 5 行的 UPPER。换用已规范化的字段，补齐样本和清单后 BR021 仍为 FORBIDDEN。显式映射至 S001 后两份 CSV 的范围列同步变化。发布后复制命令核验 `tickets.open_count`，REST 和 MCP 均为 1 |
| `uv run --locked --no-dev python tools/tour/lifecycle.py` 与 `.venv/bin/python tools/tour/agent.py --model qwen3.8:27b` | 自动版本演练 1.45 秒，三端 3 → 2 → 3。可选本机模型通过 MCP 查询 D06 与 D04，正确说明 D06 为 0，D04 未就绪，无法合计 |
| `uv sync --locked`、`uv run --locked python tools/ci.py`、`uv run --offline --locked python tools/ci.py --m3` | 基线通过。新增检查先失败再通过。最终 102 项测试通过，参考与正式内核各 24/24、6 项标准检查，库存 3/3，两协议 6/6，Chromium 通过 |
| `tools/tour/check.py`、`tools/tour/check_player.py`、`tools/tour/check_assess.py` | 图文、字幕、四段视频、七个章节与播放恢复通过。英文桌面、中文手机宽度下切换条件、补工时、测算亏损和无解情形通过。示例首年 80 → 64 小时，缺清单时隐藏收益，假设再投入 16 小时则节省为 0 |

试用为自动化模拟首次开发者流程，只用本机合成数据。工时为假设，运行耗时不能代表人工接入成本。未连接客户数据库，未验证企业实际授权或独立开发者的完成时间。下一步请有现成业务 SQL 的开发者用脱敏结构做试用，记录预检卡点与五类实际投入。

## 2026-12-18 · P2 已有 SQL 接入评估与版本复用

从公开提交 `e4d2ec2` 的独立副本更新中英文首页、快速指南、[接入评估](sql-migration.zh-CN.md)和[版本演练](version-reuse.zh-CN.md)。新增合成订单、三组双语图、两段 1080p 无声录屏、四份字幕、21 秒动图和浏览器本地工时估算。未变更运行时代码、依赖或软件版本。

| 复验步骤 | 实测结果 |
|---|---|
| macOS / Python 3.13.12，独立目录、空 uv 缓存，`uv sync --locked --no-dev` | 4.86 秒。已装 Git、Python、uv。原六场景与五部门 SQL 对照仍符合预期 |
| `uv run --locked --no-dev python tools/tour/lifecycle.py` | 3.04 秒。合成订单在临时工作区模拟审核，控制台、REST 和同一 MCP 会话均返回 3 → 2 → 3，九次查询都有追踪 ID，输入与输出结构稳定 |
| 向导录制、独立目录 `tools/tour/record_orders.py --quick` 和单独调用试跑接口 | 缺清单为 NOT_READY，应到 3 实到 4 为 CHECK_FAILED，均无 data。新版草案试跑为 2 时，查询已发布版仍为 3。发布后为 2，回滚恢复 3 |
| `uv sync --locked`、`uv run --locked python tools/ci.py` 和 `uv run --offline --locked python tools/ci.py --m3` | 基线通过，新增检查先失败再通过。最终 93 项测试通过，参考和正式内核各 24/24 与 6 份标准检查，库存 3/3，REST 与 MCP 6/6，Chromium 验收通过 |
| [录屏与检查命令](../tools/tour/README.md) | `check.py` 验证文档链接、12 份双语图、两份动图、四段视频和六份字幕。`check_player.py` 验证桌面与手机宽度下七个章节和对应字幕。`check_assess.py` 覆盖适用性判断、正负收益、无变更、无效输入和语言切换，页面加载后操作未发出网络请求 |

首次部署后从公开主分支 `03d723d` 重新克隆，按 README 复验通过。四组托管检查通过。公网评估页与新视频直达链接验证通过。连续跳转时遇到浏览器停留在主片 66 秒等待分段数据，增加播放等待五秒后的完整文件恢复。用拦截分段请求的独立浏览器测试先复现超时，修复后从 66 秒继续播放并成功切换视频。四个完整视频请求均返回 200 且内容与本地一致。

工时示例为假设，调整现有每端变更工时可使首年节省从 16 变为 −8。自动执行时间不代表人工接入成本。本轮只验证本机合成数据，未验证独立新手、客户授权、生产数据库或跨服务切换。下一步请有业务 SQL 的开发者记录一次实际变更的分角色工时，检验假设。

## 2026-12-18 · 开发者试用反馈 P0 与 P1

以公开提交 `b5c3835` 为基础，从[快速指南](quickstart.zh-CN.md)重新试用。中英文首页增加五部门 SQL 对照、视频封面与章节。控制台复制 MCP 命令时使用真实换行。示例客户端默认核对版本和业务结果，只有指定 `--expect` 才额外核对预期值。六场景交互终端显示表格，管道、重定向与单产品调用保留 JSON。运行内核的授权与质量策略未改动。

| 本机复验 | 实际结果 |
|---|---|
| macOS / Python 3.13.12，独立候选目录，空缓存 `uv sync --locked --no-dev` | 同步 4.57 秒。已具备 Python、uv 和浏览器。耗时只代表该机器的本次运行 |
| `PYTHONPATH=src .venv/bin/python -m dpr demo` 与 `.venv/bin/python tools/tour/compare.py` | 终端六行场景。D06 和 D04 原始计数都是 0，仅 D06 核验成功。D03 原始计数 1，应到 2 条实到 1 条，拒绝报告 |
| 控制台模拟、恢复、制作、导出、审核与版本切换 | D06 恢复为 0，D01 恢复为 2，ZIP 校验通过。剪贴板回归修复前失败，修复后将命令原样交给 zsh，完成 MCP 初始化、列出工具并查到 S001 的 3 车次 |
| `uv run --offline --locked --no-dev python tools/demo_m2.py` 与 `.venv/bin/python tools/tour/query.py` | 内置协议结果 6/6。新产品发布 3，升级过滤 E001 后 2，回滚后 3，两种协议一致。升级后 `--expect 2` 成功，`--expect 3` 清楚报告预期与实值并退出 1 |
| `.venv/bin/python tools/tour/agent.py` | 本机 Ollama 与 qwen3.8:27b 经真实 MCP 客户端完成检索、描述与两次查询，回答 D06 为 0，D04 暂缺，不能合计。使用独立合成宿主，模型只供可选演示 |
| `uv sync --locked`、`uv run --locked python tools/ci.py` 与 `uv run --offline --locked python tools/ci.py --m3` | 基线通过。新增测试先失败再通过。最终 91 项通过，参考和正式内核各 24/24、6 份标准文件，库存变体 3/3，浏览器验收通过 |
| [录屏与复验命令](../tools/tour/README.md) | 两段 1080p 无声视频和 GIF 解码成功。Chrome 桌面与手机宽度验证播放、章节跳转与视频切换。[公网播放器](https://kufeng76.github.io/datumpact/?lang=zh) 已用同一脚本复验。部署使用独立静态站点，仅包含播放器、两段演示、主片字幕和静态站点标记 |

本轮为自动操作与维护者视角的复验。独立新手用时、其他模型回答和生产部署没有验证。下一步请独立开发者只读公开指南，记录对 D03、D04 的解释与首次接入卡点。

## 2026-12-18 · 开发者首次体验与录屏

以公开主分支 `be3cd0d` 为基础，在独立副本整理[中文](quickstart.zh-CN.md)与[英文](quickstart.md)试用路径、三组双语 SVG、25 秒动图、约 2 分 45 秒的 1080p 无声录屏及两份字幕。保留[原命令与操作说明](commands.zh-CN.md)。使用当前控制台的 SQL 向导，未改运行时代码、依赖或产品版本。

- macOS、Python 3.13.12 本机执行 `uv sync --locked`、`uv run --locked python tools/ci.py`、`uv run --offline --locked python tools/ci.py --m3`。88 项测试通过，参考与正式内核各 24/24、标准文件各 6 份、库存变体 3/3。真实浏览器验证试跑、导出、审核发布、回滚与移动布局。
- 新目录按 `uv sync --locked --no-dev`、`PYTHONPATH=src .venv/bin/python -m dpr demo`、`uv run --offline --locked --no-dev python tools/demo_m2.py` 复验。CLI 六项符合预期，REST 与 MCP 一致 6/6。独立浏览器驱动操作该目录的控制台，用默认模板发布 `sandbox.volume` 后运行 `.venv/bin/python tools/tour/query.py`，REST 200 和 MCP 均为 OK，S001 返回 3 车次。
- 依照[录制说明](../tools/tour/README.md)生成并检查媒体。`.venv/bin/python tools/tour/check.py` 在缺少指南时首先失败，完成后通过链接、图示、媒体解码、字幕与六项结果检查。人工抽查了首帧、零值、异常、恢复、向导和客户端画面。
- 以上均为合成数据。五分钟是依赖就绪后的体验目标，未计时独立新手。未验证客户环境、第三方模型或生产部署。下一步请首次接触项目的开发者独立解释 D06 与 D04 的区别，记录首个卡点与用时。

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

## M4 · 2026-12-17 本机双引擎只读集成

起点 main 6207b35，工作区干净。先执行 `uv sync --locked`、`uv run --locked python tools/ci.py` 和 `uv run --locked python tools/ci.py --m3`，基线 74 项全部通过。新增仅选装的 lab 依赖 PyMySQL 1.2.4，未改原验收文件、默认工作流或许可。实验使用 Apple Silicon、macOS 26.5、Python 3.13.12、uv 0.11.18、Docker 29.6.1。本轮没有连接客户网络，未动用已有数据库、真实身份或数据。代码在本机分支 feat/m4-readonly-lab，未提交、推送或发布。

### 复现与结果

开箱步骤、固定镜像摘要、表结构边界和真实试点放行表见 [M4 操作指南](06-M4.md)。以下命令在镜像和 Chromium 已缓存的工作区运行。

```sh
uv sync --locked --extra lab
uv run --offline --locked --extra lab python tools/ci.py --m4
```

首轮严格验收得到 82 项通过。M1 参考及正式各 24/24，标准描述各 6 份，库存变体 3/3，SQLite WAL 并发通过。M2 双协议 6/6，M3 Chromium 浏览器全流程通过。MySQL 和 Doris 各自新建独立宿主，使用已有两行业产品，经试跑、审核、发布和重启后的真实 REST 与 MCP 客户端分别查验。最后输出 `PASS M4 all`、`M4 local integration checks passed.`。

| 实测项 | MySQL 8.0.45 InnoDB | Apache Doris 2.1.9 FE 与 BE，构建 3390475e02 |
|---|---|---|
| 同请求一致性 | 事务表显示 READ ONLY、REPEATABLE READ。清单后写入提交，当前 D01 为 2，下次为 3 | 单表 DUPLICATE KEY、单分桶，EXPLAIN 单扫描。S003 聚合后补传，本次对账仍失败，下次为 2 |
| 异常及权限 | D06 为真零，缺失、对账失败、越权和写入受拒。增加 UPDATE 权限后读取被拒，撤销恢复。改 MyISAM 后禁止查询与激活 | S002 真零，S004 重复，S005 缺清单，S006 未发布，S007 清单冲突，S009 越权。写入受拒。追加 LOAD_PRIV 后查询和激活失败 |
| 取消和回收 | 500 毫秒预算，460.2 毫秒返回 TIMEOUT，无 data。服务端 MAX_EXECUTION_TIME_EXCEEDED 增加 1，读会话归零，后续请求成功 | 连续请求后 SHOW PROCESSLIST 读会话归零。未实测 Doris 服务端超时取消 |
| 扫描量 | Performance Schema 主查询 27 次，累计检查 133 行，含试跑和不同范围 | FE 审计最近 20 次单语句共扫描 80 行 |
| 顺序调用 20 次 | P95 38.72 毫秒，意外失败 0/20 | P95 61.76 毫秒，意外失败 0/20 |

从源码文件清单另建干净目录，使用全新虚拟环境执行 `uv sync --offline --locked`、`uv run --offline --locked python tools/ci.py --m1`，通过 82 项测试。再安装 lab 并运行完整 --m4，复验 82 项和全部集成通过。第二次 MySQL 超时 458.6 毫秒，P95 35.41 毫秒，Doris P95 61.25 毫秒，均为 0/20 意外失败。测试结束后核对无遗留本轮容器或网络。第一次和第二次严格验收的本机日志分别保存在 `var/m4/strict.log` 和 `var/m4/clean-m4.log`。

### 缺口和下一步

- 正常拉取 BE 的大层进度停滞后，按官方 OCI 清单分段获取并逐层校验摘要，导入 ARM64 镜像。Docker 虚拟机映射上限 262144 低于上游默认 2000000，实验容器内使用 SKIP_CHECK_ULIMIT，仅作小样本验证，未改变本机内核。生产部署需按上游要求单独核验。
- 两套引擎仅使用本机合成数据、临时账号和每请求独占连接。P95 包括 Service 调用与新建连接，不能用作生产容量承诺。未验证连接池、网络故障、分布式副本、跨表 Doris 快照、客户授权或真实生产数据。本次没有运行 GitHub 托管 M4。
- 真实试点待批准。先确定企业和高速场景各自的业务对照、清单生产者、测试范围、性能上限和撤销人。准备隔离网络、TLS、企业身份和凭据轮换，核验精确引擎版本与数据发布模型后再单独评审。任何无法保证一致性或授权边界的配置不得上线。

## M4 预览 v0.1.0a3 · 2026-12-17 发布复核

基于 6207b35 的本地 M4 工作树重新同步锁定依赖并运行默认检查，起点 82 项通过。独立 Codex 评审代理只读检查源码、测试与安全边界，主流程另行复现、修复并运行实库集成。复核不是第三方安全认证。

| 复核发现 | 修复与验证 |
|---|---|
| Doris 表定义中的注释可能误导键模型判断 | 限定 SHOW CREATE 的真实子句。集成环境替换成含误导注释的 UNIQUE KEY 表后，查询与重新激活均被拒 |
| 跨方言隐式转换可改变指标，非标量投影不适合此读路径 | MySQL 仅允许验证过的计数、去重和类型匹配谓词。跨类型比较和原始列投影先复现再拒绝 |
| 元数据或聚合返回结构异常时可能抛出未捕获错误 | 校验元数据与聚合形状，错误经统一执行器返回 SOURCE_UNAVAILABLE 且无 data。额外限制 Doris 会话不得跨范围复用结果 |
| MySQL 缓冲游标可能接收不必要的结果行 | 顶层业务查询最多返回两行。256 条冲突清单仍在预检阶段拦截 |
| Doris 内置特权账号初始化不完整 | 原流程实测 admin 可空口令登录。现先在容器内部设置两组独立随机口令并关闭本机免密检查，再启动转发。实测 root、admin 均拒绝空口令 |

独立评审复查后确认原五项在本机预览范围内关闭，运行 `tests.test_m4_review` 六项通过。主流程运行 `uv sync --locked --extra lab` 和 `uv run --offline --locked --extra lab python tools/ci.py --m4` 得到 88 项通过，参考与正式各 24/24，库存 3/3，REST 与 MCP 6/6，Chromium 全流程及两套真实引擎的合成数据集成通过。MySQL 取消 457.6 毫秒，服务端超时计数加一。两者读会话均归零，各 20 次顺序调用意外失败均为 0，MySQL 和 Doris 的 P95 分别为 38.41 和 76.80 毫秒。扫描量与上表一致。

原 M4 记录是发布前的阶段结果。版本发布信息以 [GitHub 预览页](https://github.com/kufeng76/datumpact/releases/tag/v0.1.0a3) 为准。托管工作流覆盖单元测试和 M1 至 M3，Docker 集成由本机执行。慢速分包、并发 DDL、Doris 服务端取消与真实业务环境仍未验证。下一步只准备受控试点材料，不开放远程连接。

### 发布候选的托管回归

第一次推送的候选 1beb5e2 在 [Ubuntu Python 3.12 的浏览器任务](https://github.com/kufeng76/datumpact/actions/runs/50053388517/job/154305299919) 中等待“回滚版本”超时。用 Playwright 暂留发布后自动查询的响应，复现查询期间点击“版本管理”被丢弃。改为允许即时切换本地标签，保留操作串行保护，查询完成后继续显示所选页面。回归在真实查询返回前后分别断言回滚按钮可见，并沿用实际回滚和 REST 复查。本机连续三次通过，未延长超时、跳过原有流程或调整参考基线。最终托管结果见对应发布提交的 Actions。

## 2026-12-17 · M5.1 → M6.1 → M5.2 本地开发验收

基于 main 的 be3cd0d（v0.1.0a3），初始工作区干净。使用 Apple Silicon 本机、独立临时虚拟环境和合成数据，先执行 `uv sync --locked` 与 `uv run --locked python tools/ci.py`，88 项通过。未改锁文件、参考程序、原断言、样例、许可或远端。未提交或发布。参见 [Studio 指南](07-Studio.md) 和 [PR 草稿](PR-Studio.md)。

| 交付 | 先复现与修复 | 最终覆盖 |
|---|---|---|
| M5.1 | 缺少通用构建接口，定制名称未带入预览，无样本 ZIP 接口初始返回 400 | 入库单变体自动提取参数、唯一键候选、编译五份 DPS、下载 draft，拒绝歧义、越权、额外参数、写入和范围绕过 |
| M6.1 | 草稿操作初始为未知操作，浏览器找不到工作台。另复现更改清单状态后确认勾选保留，已清除过期确认 | 目录筛选、编辑、重开、删除、冲突拒绝、重启、消费端不可见、清除样本与确认、手机布局 |
| M5.2 | 辅助接口及浏览器入口缺失 | 离线句式、可替换 Provider、固定回环 Ollama、结构化响应校验、异常拒绝、取消与采用、缺清单禁止发布 |

### 最终复验

项目根目录执行，使用已缓存的锁定依赖、Chromium 和 M4 镜像。不同 Python 版本分别设置独立的 UV_PROJECT_ENVIRONMENT。M3 命令已包含 Studio 和离线助手，M4 包含 M3。模型验收为额外显式步骤。

```sh
uv sync --locked
uv run --locked python tools/ci.py --m1
uv run --offline --locked python tools/ci.py --m3
uv sync --locked --extra lab
uv run --offline --locked --extra lab python tools/ci.py --m4
DPR_OLLAMA_MODEL=qwen3.8:27b uv run --offline --locked --extra lab python tools/browser_m3.py --with-model
```

- CPython 3.11.14、3.12.12 分别运行 --m3，3.13.12 运行 --m1 和 --m4，均退出 0。最终 101 项测试通过，较起点新增 13 项。参考及正式各 24/24、各 6 份标准文件，库存 3/3，REST + MCP 6/6，原 Chromium 向导、版本回滚和 Studio 流程通过。Starlette 对当前锁定的 TestClient/httpx 组合发出弃用提示，未改依赖。
- Browser 插件不可用，按仓库流程用 Playwright Chromium 访问 127.0.0.1 临时端口。1440×960 与 390×844 检查页面标题、目录、搜索与状态、编辑器、建议弹窗、按钮和换行。无空白页、错误遮罩、横向溢出或新流程控制台报错。原有视觉体系保留。无其他浏览器或真机结论。
- 实际本机 Ollama qwen3.8:27b 根据合成需求建议按仓库统计 phase 为 OK 的入库单。浏览器确认建议后缺清单返回 NOT_READY，无发布按钮。提供两行样本和独立应到数 2，试跑通过，模拟人工审核激活后页面与 REST 均为 1。另用本机模型生成执行中且计划日期早于业务日的条件，项目样本试跑为 2。只说明这些输入通过，模型可能遗漏或误解其他业务条件。
- 本机 Docker MySQL 8.0.45 和 Doris 2.1.9 输出 PASS M4 all。MySQL 服务端超时计数加一，457.9 ms 返回。两种引擎读会话归零，20 次顺序请求各 0 次意外失败，P95 分别 61.44 和 74.89 ms。检查无遗留本轮容器或网络。此项为原 M4 路径回归，Studio 新建产品仍只发布至 SQLite 沙箱。
- 已执行 node --check 检查两个脚本，git diff --check 通过。没有运行托管 Actions、企业身份、生产负载或客户库验证。

### 限制及下一步

只支持单机受信管理员、受限单表 COUNT 与已有沙箱权限类型。草稿数据库含明文定义，不能存放秘密。模型默认关闭，仅配置本机可信推理服务，未接入云端。清单独立性与业务口径需人工确认。下一步可依据试用反馈排期 M5.3 测试辅助、M6.2 版本对比和业务审核，真实试点仍需授权。

## 2026-12-17 · M5.3 自动测试与修复、M6.2 版本对比与审核

本轮保留 main be3cd0d 上轮未提交的 Studio 差异。使用本机临时环境，先执行 `uv sync --locked`、`uv run --locked python tools/ci.py`，起点为 101 项测试通过。使用已有依赖缓存、Chromium、Docker 镜像和本机 Ollama。未更改原测试断言、参考基线、依赖、版本、许可或远程配置。仅限合成数据。详见 [操作指南](07-Studio.md) 与 [本地 PR 草稿](PR-Studio.md)。

### 完成和复现

| 阶段 | 先观察到的问题 | 修复与证据 |
|---|---|---|
| M5.3 | 试跑无场景报告、诊断或独立预期值。故障注入后仍获取审核凭证 | 根据编译计划生成 9 个隔离场景，复用执行器核对状态、阶段、规则和数据边界。另可填独立预期值，测试异常或业务不符均阻断。支持 JSON 报告、定位输入、显式修复日期格式及辅助重写 SQL |
| M6.2 | 审核弹窗只有候选 SQL，不能对比旧版。输出变化无额外确认，停用后可切换授权属性 | 对比 8 类定义与前后摘要，拒绝身份属性切换及重版，接口变化需额外确认。支持按原因退回、作废旧凭证、重新试跑、审核与历史对比。批准记录、最终结果复核与部署在目录事务内完成 |
| 复核 | 隔离测试全过时，报告缺少原样本失败状态。停用后损坏的部署引用可能被识别为首次发布 | 报告区分 trial 与用例结果，携带草案摘要。历史基准不存在或摘要不符时拒绝对比或审核。另验证回滚后基准、旧凭证与最终数字不符时的事务回退 |

### 验收命令与结果

每个 Python 版本使用独立的 UV_PROJECT_ENVIRONMENT。下列步骤在项目根目录运行，基础环境与 M4 环境的复现要求见 [M4 指南](06-M4.md)。浏览器命令可追加 `--screens` 和工作区外的截图目录。

```sh
uv sync --locked
uv run --locked python tools/ci.py
uv run --locked python tools/ci.py --m1
uv run --offline --locked python tools/ci.py --m3
uv sync --locked --extra lab
uv run --offline --locked --extra lab python tools/ci.py --m4
DPR_OLLAMA_MODEL=qwen3.8:27b uv run --offline --locked --extra lab python tools/browser_m3.py --with-model
```

- M5.3 首轮 --m3 为 106 项通过。最终 CPython 3.11.14、3.12.12 的 --m3 和 3.13.12 的 --m1、--m4 均退出 0，各 116 项通过，较起点新增 15 项。参考与正式各 24/24、6 份标准文件，库存 3/3，REST 与 MCP 6/6。保留既有 Starlette TestClient/httpx 弃用提示。三个 JS 文件通过 node --check，git diff --check 通过。
- 当前环境无 Browser 插件，使用仓库 Playwright Chromium 访问临时 127.0.0.1 端口。验证 1440×960 桌面和 390×844 手机视口。页面标题、内容渲染、控制台、截图和交互均通过。自动测试覆盖日期修复、独立预期不符隐藏指标、重新核验 10/10、下载脱敏报告。版本 1.0.0 试跑为 2，1.1.0 更改口径后为 3。完成退回、修改、重新试跑、确认发布、查看决定和历史对比，另验证不兼容变更确认按钮。无新流程页面错误、横向页面溢出或异常遮罩。
- 本机 qwen3.8:27b 真实浏览器验收退出 0。先回归 M5.2，再对入库单故意去掉过滤条件，独立预期 1 阻断发布。修复请求只带需求、DDL、提供方选项和沙箱类型。模型建议补回 phase 为 OK 的条件，显式采用后版本 1.0.1、清单、样本与预期保持，重新核对并试跑为 1，测试 10/10。未发布该修复候选。
- Docker 实验输出 PASS M4 all。MySQL 8.0.45 超时 456.8 ms，服务端超时计数加一。MySQL 和 Doris 2.1.9 均回收全部读会话，20 次顺序请求各 0 次意外失败，P95 分别为 55.44 和 65.05 ms。无遗留实验容器或网络。这是原 M4 路径回归，不能推导生产容量或客户场景表现。

### 边界和下一步

只在本地受信单管理员 Studio 对受限 SQLite COUNT 产品启用。自动测试不证明业务定义正确，业务预期值、清单独立性与模型建议仍需人工核验。审核记录不提供企业身份分离或外部防篡改能力。未运行托管 Actions、其他浏览器、真实客户试点或生产部署。后续可独立评估 M6.3 运行监控和 M6.4 多角色协作。保留本地差异，未提交、推送或发布。

## M6.3 · 运行监控与质量运营（2026-12-17，本地未发布）

沿用 M5.1 至 M5.3、M6.1 至 M6.2 的本地开发目录。修改前锁定同步和默认 CI 通过，116 项测试，参考与正式各 24/24，库存 3/3。未改原参考程序、断言、依赖、锁文件或版本号。参见 [操作说明](07-Studio.md#m63--运行监控与质量运营) 和 [本地 PR 草稿](PR-Studio.md)。

### 交付与复核

| 范围 | 结果 |
|---|---|
| 监控概览 | 复用 events.sqlite。按产品、版本和 1 小时、24 小时、7 天窗口统计调用、成功率、平均及 P95 耗时、趋势与各状态分布。单次读取使用同一 SQLite 快照，翻页固定截止时间 |
| 质量运营 | 批次未就绪、质量检查失败和输出异常按产品、版本、阶段、状态、规则聚合。支持查看记录、按追踪 ID 查找、逐条确认和复查待确认列表。独立记录首次确认时间，原追踪、质量判定和健康观测不变 |
| 健康与授权 | 仅管理员可查看监控。读取观测复用消费端授权，按当前版本、来源绑定、日期和范围隔离，不访问业务库。来源绑定未经审核发生变化时返回 SOURCE_UNAVAILABLE，重新审核激活后新绑定无观测时返回 UNKNOWN |
| 先失败后修复 | 初始接口返回未知操作，浏览器无监控入口。补测发现时间浮点换算将整 5 分钟边界放在前一段，改用 UTC 原始时间戳比较，相隔 1 微秒的测试通过。手机再次点当前菜单未收起侧栏，修复后新增回归通过 |

### 验收命令与证据

在仓库根目录使用独立 UV_PROJECT_ENVIRONMENT。基础环境先执行锁定同步。M4 依照[本地实验指南](06-M4.md)运行，模型路径额外使用本机已经安装的模型。浏览器命令可追加 `--screens` 和工作区外目录。

```sh
uv sync --locked
uv run --locked python tools/ci.py
PYTHONPATH=src uv run --locked python -m unittest tests.test_monitor
uv run --locked python tools/ci.py --m1
uv run --offline --locked python tools/ci.py --m3
uv sync --locked --extra lab
uv run --offline --locked --extra lab python tools/ci.py --m4
DPR_OLLAMA_MODEL=qwen3.8:27b uv run --offline --locked --extra lab python tools/browser_m3.py --with-model
for script in src/dpr/web/*.js; do node --check "$script"; done
git diff --check
```

- 新增 9 项独立测试通过，含旧事件库升级、空窗口、模拟排除、权限、脱敏、时间和版本边界、分页、分类、确认幂等性与重启。CPython 3.11.14、3.12.12 的 --m3 和 3.13.12 的 --m1、--m4 全部退出 0，各 125 项通过。参考与正式各 24/24、6 份标准文件，库存 3/3，双协议 6/6。保留 Starlette TestClient 使用 httpx 的既有弃用提示。四份 JS 语法检查及差异空白检查通过。
- 使用仓库 Playwright 驱动 Chromium 访问临时回环端口，无专用 Browser 插件。桌面 1440×960、手机 390×844 通过，检查页面标题和地址、状态分布、按版本过滤、翻页、健康读取及切换范围清空旧显示、规则定位、追踪详情、确认和再次触发。无监控页面错误、外部请求或页面横向溢出。带截图的验收中，部门产品记录 20 次，成功 17 次，授权拒绝 1 次，质量异常 2 次。确认对账失败并再次调用后总数 21，质量异常 3，待确认 2。
- 在一次性工作区另做合成数据量检查。用 100000 条追踪，每秒一条、每十条一次 OUTPUT_INVALID，耗时循环 0 至 99 毫秒。7 天窗口核对 90% 成功率、10000 条待确认、平均 49.5 毫秒、P95 为 94 毫秒、首屏 10 条。单次本机报表计算 192.9 毫秒，仅作正确性抽查。
- 本机 qwen3.8:27b 的生成建议、缺清单阻断和修复复验通过。累计 M4 实验通过，MySQL 8.0.45 超时 457.5 毫秒且服务端超时计数增加 1。MySQL、Doris 2.1.9 各 20 次意外失败为 0，P95 分别为 37.37 和 64.22 毫秒，读会话归零，无遗留实验容器和网络。均为已有路径回归，M6.3 本身不依赖模型或容器。

### 边界和下一步

限可信本地单管理员、已有正式查询追踪和被动观测。没有后台探测、外部通知、自动修复、事件过期清理或跨用户责任分派。仅用合成数据，未做客户环境、生产容量、其他浏览器或托管 Actions 验证。下一步可独立评估 M6.4 多角色协作和确认权限。未提交、推送或发布。

## M6.4 · 多角色协作与权限管理（2026-12-17，本地未发布）

保留此前 M5.1 至 M6.3 的本地改动。开发前锁定同步和默认 CI 通过，125 项，参考及正式各 24/24，库存 3/3。未改原参考程序、断言、依赖、锁文件或版本号。使用步骤与权限表见[多角色指南](08-Team.md)，评审和回退注意事项见[本地 PR 草稿](PR-Studio.md)。

### 交付与先失败后修复

| 范围 | 复核结果 |
|---|---|
| 成员授权 | 首轮 8 项新测试因缺少成员操作而失败。新增独立随机密钥、服务端摘要校验、授权修订保护、角色变更时重签、撤销和变更记录。成员密钥不能调用 REST，原消费令牌不能管理控制台 |
| 开发与审核 | 草稿按成员隔离，试跑凭证绑定提交人和授权修订。待审候选保存在服务内存，审核者只能查看定义和验证摘要、批准或退回。验证已撤回、过期基准、越权或重放均不能发布。两位审核者并发决定只有一次成功，批准和发布沿用同一事务 |
| 消费与运维 | 消费查询限定单个产品和范围，并再次核对宿主授权。越权响应无 data。运维可监控、确认、停用及回滚，不能查询业务指标。复核发现旧记录缺少操作人，新增部署归属和首次确认人，验证重复确认不会覆盖 |
| 兼容与界面 | 验证旧草稿和旧审核表升级、成员重启保留、待审重启清除。浏览器初始缺少成员入口。桌面和手机验收补充五个独立会话。手机页头一度截断名称，缩短小屏导航后新增宽度断言和完整 Chromium 回归均通过 |

### 实测命令与结果

各 Python 版本使用独立 UV_PROJECT_ENVIRONMENT。本地实验和模型回归使用已缓存的合成实验环境。浏览器命令可追加 `--screens` 和工作区外目录。

```sh
uv sync --locked
uv run --locked python tools/ci.py
PYTHONPATH=src uv run --locked python -m unittest tests.test_team tests.test_monitor tests.test_version_review
uv run --locked python tools/ci.py --m1
uv run --offline --locked python tools/ci.py --m3
uv sync --locked --extra lab
uv run --offline --locked --extra lab python tools/ci.py --m4
DPR_OLLAMA_MODEL=qwen3.8:27b uv run --offline --locked --extra lab python tools/browser_m3.py --with-model
uv run --offline --locked --extra lab python tools/browser_m3.py
for script in src/dpr/web/*.js; do node --check "$script"; done
git diff --check
```

- 新增 11 项测试。权限、监控和审核专项合计 29 项通过。CPython 3.11.14、3.12.12 的 --m3 和 3.13.12 的 --m1、--m4 均退出 0，各 136 项通过。参考和正式各 24/24、6 份标准文件，库存 3/3，REST 与 MCP 6/6。保留已有 Starlette TestClient/httpx 弃用提示。五份 JS 语法、已跟踪和新增文件的空白检查通过。
- 采用仓库 Playwright Chromium 访问临时回环端口。1440×960、390×844 验证五个独立上下文。管理员为四角色授权，消费成员只能选择 D06，实测指标为 0。开发提交 team.overdue，业务审核按口径退回、开发重新试跑提审、审核批准，运维刷新后看到版本操作。管理员撤销消费权限，原标签页再次查询收到预期的 403 并退回登录，运维主动退出。无意外页面错误、外部请求或横向溢出。
- 本机 qwen3.8:27b 生成和修复两条回归路径通过。MySQL 8.0.45 超时 457.0 毫秒，服务端超时计数加一。MySQL 与 Doris 2.1.9 各 20 次顺序请求，意外失败均为 0，P95 分别为 38.50 和 61.11 毫秒，读会话归零。实验容器和网络已回收。均为既有路径回归，成员协作不依赖模型或 Docker。

### 限制与下一步

仅限可信本机和合成数据。管理员保留原有直接发布能力。成员密钥跨启动有效，可重签或撤销。待审内容随服务退出而清除，需要重新试跑。未做生产、客户、其他浏览器或托管 Actions 验证。下一步可按试点需要评估强制职责分离、企业身份接入和待审持久化。保留本地差异，未提交、推送或发布。

## 第一阶段 · DatumPact 品牌与仓库统一（2026-12-18）

项目和仓库名统一为 `datumpact`，产品品牌为 DatumPact（数契）。沿用 DatumPact Runtime（DPR）作为执行引擎名称，DatumPact Spec（DPS）和 DatumPact Studio 分别指产品包规范和工作台。见[本地 PR 草稿](PR-Brand.md)。

- 更名前在原目录执行锁定同步和默认 CI，136 项通过。已记录原有分支、标签、发布和文件摘要。更名前的 136 个已跟踪和未忽略的新增文件，在目录迁移后、编辑品牌文案前逐一校验一致。保留原有 M5 和 M6 本地开发成果。
- GitHub 原仓库已就地更名为 [kufeng76/datumpact](https://github.com/kufeng76/datumpact)，简介已更新。GitHub API 和连接器核对仓库 ID 均为 `1500480881`，可见性 public，默认分支 main，HEAD 仍为 `be3cd0d59db094580ea54f06346ed0e6b493f352`。前后 1 个分支、3 个标签的引用和 3 个 Release 的 ID、标签、标题及草稿状态相同。旧仓库地址仍可解析到同一仓库。
- 本地工作树根目录改为 `datumpact`，origin 读写地址更新为 `https://github.com/kufeng76/datumpact.git`，上游仍为 origin/main。旧目录名保留为相对符号链接，兼容已有虚拟环境和沙箱的绝对路径。核对 2 份已有本机沙箱配置中的 4 条路径仍指向原文件，未改写绑定或凭据。
- 双语 README、工程及贡献文档、运行说明、页面标题、仓库链接和 Python 项目元数据已更新。Python 分发名和 MCP 服务标识保留 `datumpact-runtime`，导入名 `dpr`，入口 `python -m dpr`。版本、锁文件、许可、运行行为和历史发布标题未变。
- 新增品牌测试先复现仓库元数据缺失与旧控制台标题。原有四处浏览器标题断言的预期值随品牌改为“数契 · DatumPact”，仍对完整标题做精确匹配。原项目身份、参考程序和库存测试未修改。

### 验收

```sh
git remote -v
git ls-remote --symref origin HEAD
git ls-remote --heads --tags origin
gh api repos/kufeng76/datumpact
uv sync --locked
uv run --locked python -m unittest tests.test_brand tests.test_bootstrap
uv run --locked python tools/ci.py
uv run --locked python tools/ci.py --m1
uv sync --locked --extra lab
uv run --offline --locked --extra lab python tools/ci.py --m4
git diff --check
```

在新目录以独立的 CPython 3.13.12 环境验证。专项 7 项通过。默认 CI、显式 --m1、累计 --m4 各 138 项通过，参考与正式各 24/24 和 6 份标准文件，库存 3/3。REST 与 MCP 6/6，Chromium 的 M3、Studio、M5.3、M6.2 至 M6.4 均通过。MySQL 和 Doris 的本地合成实验通过，各 20 次顺序请求无意外失败，读会话归零。无遗留实验容器或网络。JS 语法、本地文档链接和差异空白检查通过。

### 边界和下一步

本轮仅执行仓库原地更名和简介更新。代码与文档变更保留在本地，未提交、推送或发布，GitHub 首页 README 仍随当前远程提交显示。原 Codex 侧栏项目标签仍沿用旧目录名。发布前需单独评审本地差异。待迁移原路径引用并复验宿主绑定后，再评估移除本机兼容链接。未执行源码模块重构、托管 CI 或客户环境验证。

## 第二阶段 · 工程模块化与旧目录清理（2026-12-18）

### 实现与基线

重构前从更名后的工作树执行锁定同步和默认 CI，138 项通过。前一阶段保留的兼容目录链接已在本轮移除。见[工程架构](09-Architecture.md)、[决策记录](decisions/0002-modules.md)和[本地 PR 草稿](PR-Modules.md)。

- 拆出 `contracts`、`connectors`、`runtime`、`authoring`、`assistant`、`studio`、`api`、`cli` 子包。保留 `web`、`dpr.acceptance` 和合成示例入口。旧导入经显式导出指向相同实现。
- 宿主继续核验授权与绑定。探测与执行使用同一个只读会话接口。连接器管理驱动、快照与资源释放。共享执行器保持清单、质量、输出、错误和超时策略。
- 新增模块测试先复现旧布局缺少子包，随后验证依赖方向、独立加载环境、导入兼容与故障清理。逐项核对重构前源码定义的 144 个公开函数、类和常量，发现并补回 `dpr.assistant.FIELD`，已加入回归断言。原有测试、参考实现、库存变体、样例、Schema、依赖与工作流未改动。
- 重构前在临时合成工作区保存草稿并查询两个产品，重构后重新打开，目录、草稿内容与修订号一致，查询仍返回 2 和 3。`python -m dpr --help` 输出逐字一致。

### 本机路径迁移

- 迁移前检测到 110 个启动或激活文件和两份历史演示配置引用旧绝对路径。修复 8 个虚拟环境的入口与相关 RECORD，清理带旧路径的解释器和字节码缓存。保留历史发布目录、归档、日志、分发名及 MCP 服务标识。
- 只对两份本机内置演示配置执行一次性路径迁移。先证明 4 个新旧 SQLite 路径指向同一文件，内容与内置夹具一致。验证制品摘要、旧绑定和既有审批后，更新路径及 3 个已启用版本在 live 和 reviews 中对应的绑定摘要。未新增授权或审批，未更改审批状态、时间、凭据、数据文件、事件库或切换历史。原有健康观测保留在旧绑定下，新绑定首次正式调用前可显示 UNKNOWN。
- 确认旧路径为指向新检出的相对链接后只移除了链接。旧名既非目录也非悬空链接。删除后复验 8 套激活、解释器与命令入口，复查 3 个版本的探测与真实本机 SQLite 读取、文件摘要和数据库完整性。Git 工作树与 Codex 项目路径均显示 `datumpact`。项目内除历史日志和归档外未检出旧绝对路径引用。

### 验收命令

各 Python 版本使用独立环境，依赖由锁文件和本机缓存提供。源码副本仅包含 Git 已跟踪和未忽略的新增文件。

```sh
uv sync --locked
uv run --locked python tools/ci.py
PYTHONPATH=src uv run --locked python -m unittest tests.test_modules -v
uv run --locked python tools/ci.py --m1
uv run --offline --locked python tools/ci.py --m3
DPR_OLLAMA_MODEL=qwen3.8:27b PYTHONPATH=src uv run --offline --locked python tools/browser_m3.py --with-model
uv sync --locked --extra lab
uv run --offline --locked --extra lab python tools/ci.py --m4
for script in src/dpr/web/*.js; do node --check "$script"; done
git diff --check
```

| 本机检查 | 结果 |
|---|---|
| CPython 3.13.12 默认 CI、显式 M1、累计 M4 | 每轮 144 项通过，含 6 项模块专项。参考与正式各 24/24，标准文件检查各 6 项，库存 3/3 |
| CPython 3.11.14 和 3.12.12 累计 M3 | 各 144 项通过，双协议 6/6，Chromium 覆盖 M3、Studio、M5.3、M6.2 至 M6.4 |
| 本机 Ollama 与 Chromium | M5.2 提议、缺清单拒绝与审核发布，M5.3 独立预期不符、显式修正和重试通过 |
| MySQL 8.0.45 与 Doris 2.1.9 | 本机容器与合成数据。快照或单扫描、读权限、超时及异常清理通过。两端各 20 次顺序请求无意外失败，读会话归零 |
| 独立源码副本 | 补齐助手兼容导出后再次执行累计 M4。144 项、REST/MCP 6/6、Chromium 与双引擎均通过。MySQL 和 Doris 顺序请求 p95 分别为 37.54 ms、63.48 ms，无遗留实验容器或网络 |
| 最终核对 | 3.11 与 3.12 各复验模块及助手 11 项，3.13 复验显式 M1。5 份 JS 语法、本地文档链接及差异空白检查通过 |

### 边界与下一步

本轮仅完成单仓库内的模块化。未独立发行子包、连接客户数据库、运行托管 CI 或进行生产压测。本机实验数据均为合成数据。测试客户端仍出现既有 Starlette 与 httpx 弃用提示，后续升级依赖时处理。建议先评审模块边界与兼容导出，再按实际接入需求确定连接器和 SDK 的公开接口。工作区保留本地差异，未提交、推送或发布。

## 2026-12-18 · 产品战略与首次演示、接入

[长期产品战略规约](PRODUCT_STRATEGY.md)已由 [AGENTS.md](../AGENTS.md) 引用。定位为企业现有数据基础设施与 AI Agent、业务应用之间的可信数据产品服务层。[近期研发顺序](03-roadmap.md#近期研发顺序)先解决首次演示和第三方消费，再由试点决定语义与分析能力投入。[本地 PR 草稿](PR-Strategy.md)列出评审和回退范围。

**基线与缺口。** 当前工作区已有未提交的品牌、Studio 与模块化工作。在 macOS、CPython 3.13.12、uv 0.11.18 上先执行 `uv sync --locked` 和 `uv run --locked python tools/ci.py`，原有 144 项测试通过。已有自动比对脚本可演示六个决策，退出后不保留可供独立客户端连接的宿主。先新增 [客户端测试](../tests/test_demo_clients.py)，实测原命令拒绝 `--demo`，MCP 连接关闭、REST 未返回地址。

**实现。** 双语 README 前置六场景与 SQL 制作路径。新增 `mcp --demo` 和 `serve --demo`，每个进程在全新临时目录中复用 Studio 内置合成产品的试跑、模拟审核与激活。禁止同时指定 `--home`。MCP 使用临时身份，REST 保留本机回环与 Bearer 校验。演示业务响应标记 Demo。MCP 新增 `structuredContent`，保留原 JSON 文本。未改授权与质量策略、依赖、样例、参考程序、旧测试断言或工作流。

### 本机复验

```sh
PYTHONPATH=src uv run --offline --locked python -m unittest tests.test_demo_clients tests.test_transports tests.test_modules -v
uv run --locked python tools/ci.py --m1
uv run --offline --locked python tools/ci.py --m3
git diff --check
```

| 验证 | 结果 |
|---|---|
| 客户端、原协议、模块边界 | 13 项通过。真实 stdio 会话检索、描述、查询、读观测，结构化与文本结果一致。HTTP 缺凭据 401、越权 403。检查临时目录清理和显式宿主互斥 |
| 显式 M1 与累计 M3 | 各 147 项通过。参考和内核各 24/24、标准文件各 6、库存变体 3/3。双协议 6/6。Chromium 通过控制台、制作、审核、回滚、离线助手、监控和多角色回归 |
| 独立源码副本 | 复制已跟踪及未忽略的新增源码，使用本机缓存执行 `uv sync --locked --no-dev`。按 README 执行 `PYTHONPATH=src .venv/bin/python -m dpr demo`，一次六场景约 0.82 秒，不含依赖安装。按[临时演示宿主指南](04-M2.md#临时演示宿主)在仓库外用 MCP SDK 读取配置，D06 确认零值，D04 未就绪。按文档执行 curl 得到 200 和 409 |
| 从 SQL 到两个消费者 | 临时工作区用[入库单 SQL、DDL 和两份 CSV](07-Studio.md#从-sql-开始)经 Studio 工作区接口生成草案，独立预期为 1，模拟试跑、审核与发布。用工作区消费身份分别连接控制台 REST 和 MCP，版本一致。S001 返回 1，S002 未就绪，S009 越权，停用后不可见。失败均无 data |
| 文档 | 本地链接和锚点检查通过，差异空白检查通过 |

**边界与下一步。** 所有业务数据均为合成数据。协议 SDK 与 HTTP 客户端验证没有覆盖具体第三方 Agent 的实际选工具行为、权限委托或新手耗时。工作区消费身份与控制台成员授权分离。下一轮记录受信第三方客户端版本、首次成功与失败调用耗时及首次 SQL 制作阻碍。本轮未运行可选模型和 M4 容器实验，未访问客户环境、执行托管 CI、提交、推送或发布。保留已有 Starlette 测试客户端弃用提示。

## 首次使用路径复测

2026-12-18 · [本地 PR 草稿](PR-First-Run.md) · [近期研发顺序](03-roadmap.md#近期研发顺序)

**测试边界。** macOS Apple Silicon，CPython 3.13.12，uv 0.11.18。每轮用当前已跟踪及未忽略新增文件准备独立源码副本，从空虚拟环境和空工作区开始。依赖使用本机缓存，Chromium 由测试端驱动，SQL、DDL 和 CSV 来自[入库单示例](07-Studio.md#从-sql-开始)。OpenCode 2.5.1 以独立配置目录和独立进程连接本机 Ollama 0.40.21 的 `qwen3.8:27b`，仅开放数契工具，未修改日常 Agent 配置。所有业务数据均为合成数据，审核为沙箱模拟。分段以墙钟计时，累计项不能相加。未测网络下载、模型安装或真人学习和审核用时。

### 发现的问题与修复

1. **演示。** 六行 JSON 容易把确认零值和无数据混在一起。保留机器可读输出，中文首页先对比第二、三行，给出六场景判读表。第一次缓存安装 0.045 秒，六场景 0.642 秒。首次尝试用 Playwright CLI 时本机缺少它默认查找的完整浏览器，改用已有 Chromium headless shell，连续计时沿用仓库的 Python Playwright。
2. **已有 SQL。** 按旧说明先生成 DPS 草案再解析，可以在 0.706 秒内走到发布后的首次查询。只粘贴 SQL 与 DDL 并按主按钮“解析 SQL”，却跳过标识、口径和唯一键建议，直到最后试跑才报 `name` 无效。新增浏览器断言先复现缺少 `sandbox.accepted`。修复后两条入口共享已有建议逻辑，映射页显示实际标识和口径，保留手填内容。直接路径复测 0.418 秒试跑成功、0.705 秒发布并查到 1。日期、范围、清单、独立预期和确认仍由用户提供。
3. **接入。** 通用 stdio 配置需转换为 OpenCode 的命令数组与 `environment`。`opencode mcp list --standalone` 在本次隔离环境中显示空列表，但真实会话加载了四个工具。补充[可复现配置、提问与工作区切换](04-M2.md#opencode-接入实测)。首次从准备源码到收到内置样例回答约 118.58 秒，按本机文件时间估算，含配置排查和首次加载，不含此前准备模型与试验脚本。
4. **工具选择。** 原先 Agent 把部门编码和中英文词组拼在一起检索，匹配为空后多次换词，并重试未就绪查询。先用 MCP 客户端断言复现 `q` 缺少说明，再补充空参数列举、单个连续子串、按契约查询和未就绪不立即重试的说明。文本 JSON 保留可读中文，仍与结构化内容等价。授权过滤和查询代码未变。

### 同题 Agent 实测

在新会话直接询问“2026 年 12 月 16 日，D06 和 D04 分别有几个延期项目？不能确认的请说明原因。”未指定产品标识和工具序列。通过 OpenCode 的 JSON 事件核对每次工具名、参数、状态、失败无 `data` 和最终回答。时间覆盖启动客户端到命令退出，包含模型推理。

| 轮次 | 耗时 | 检索次数（其中空结果） | 描述 | 查询 | 最终判断 |
|---|---:|---:|---:|---:|---|
| 优化前，模型首次加载 | 68.43 秒 | 6（4） | 1 | 3 | D06 为 0，D04 未就绪 |
| 优化前，模型已加载 | 64.33 秒 | 5（2） | 1 | 3 | 同上，重复查询 D04 |
| 优化后，模型已加载 | 31.14 秒 | 1（0） | 1 | 2 | 同上，无重复查询 |
| 优化后，模型已加载 | 32.15 秒 | 1（0） | 1 | 2 | 同上，无重复查询 |

这四次是同一机器、模型与问题的观察，不能推断通用加速比例。另用 OpenCode 连接 Studio 临时工作区，45.04 秒完成入库单三范围查询。随后用 REST 和 MCP SDK 复核相同产品版本、三个范围及停用后 `NOT_FOUND`，共 0.778 秒。三种失败均无数字。

### 全新副本连续复测

| 步骤 | 计时与验收 |
|---|---|
| 复制源码、按首页运行 `uv sync --locked --no-dev` 和 `PYTHONPATH=src .venv/bin/python -m dpr demo` | 累计 1.261 秒，其中安装 0.148 秒、六场景 1.035 秒 |
| 启动 `console --no-open --port 0` 与空工作区，浏览器输入临时管理密钥 | 从启动控制台到 D01 为 2 用 0.640 秒，切 D06 为 0、模拟缺清单无数字、恢复后为 0 累计 0.917 秒 |
| 从点击 Studio 到入库单查询 | 草案 0.198 秒，独立预期试跑累计 0.435 秒，模拟审核发布并查到 1 累计 0.723 秒。含浏览器初始化、关闭等开销，全程至此 3.702 秒 |
| 读取指南中的 OpenCode 配置并换用刚发布的工作区，发送指南中的仓库问题 | Agent 命令 42.68 秒。一检索、一描述、三查询。正确引用 `stock.receipts` 1.0.0，S001 有 1 张、S002 未就绪、S009 无权限。**从准备源码到最终回答共 46.411 秒** |

浏览器由脚本按可见标签粘贴与点击，模型已加载，连接配置按指南自动填入。该结果证明本机路径可走通，不能据此认定首次使用者的十分钟目标已经达成。下一步邀请未参与开发的使用者仅按首页独立体验，分别记录阅读与配置时间、首个卡点、求助次数和对零值的解释。暂不增加新平台或模型适配层。

### 回归命令

```sh
uv sync --locked
uv run --locked python tools/ci.py
PYTHONPATH=src .venv/bin/python -m unittest tests.test_demo_clients tests.test_transports -v
PYTHONPATH=src .venv/bin/python tools/browser_m3.py
uv run --locked python tools/ci.py --m1
uv run --offline --locked python tools/ci.py --m3
node --check src/dpr/web/app.js
node --check src/dpr/web/studio.js
git diff --check
```

采用[接入指南](04-M2.md#opencode-接入实测)中的配置，在独立试用目录执行 `opencode run --standalone --format json --model ollama/qwen3.8:27b "问题"`，分别替换为两个示例问题。真实模型验收独立于默认测试。保留当前工作区的既有差异，未连接客户环境、推送或发布。

基线、显式 M1 和累计 M3 各通过 147 项，参考与内核各 24/24，库存变体 3/3。协议专项 7 项、双协议对照 6/6、Chromium 全套（含新增直接解析路径）、两份 JS 语法、文档链接和差异空白检查通过。未变更依赖，回归后用 `uv sync --offline --locked --extra lab` 恢复原有可选驱动。本轮未重复运行 M4 容器实验，仍有既有 Starlette 测试客户端弃用提示。

## 2026-12-18 · 企业 API 与非结构化数据规划

**本地 PR 草稿 · 明确上游数据源的扩展顺序与可信边界。** [长期战略](PRODUCT_STRATEGY.md#企业-api-与非结构化数据的可信边界)区分上游只读 API 与下游 REST、MCP，明确上游负责文档提取和检索，数契核验授权、版本与出处。[路线图](03-roadmap.md#数据源扩展路线)保留 P0 独立新手试用，列出 P1 企业只读 API、P2 已审核文档事实和带出处检索的评审条件与验收场景。

**文档复核。** 用 `python3` 检查上述两份文档和本记录的本地链接、标题锚点和行尾空白，均通过。`git diff --check -- docs/03-roadmap.md docs/STATUS.md` 通过。战略文件在本机尚未跟踪，已直接读取检查。

**范围与下一步。** 仅更新文档，未修改代码、DPS 格式、命令或依赖，未运行产品测试或接入企业系统。P1、P2 均未开发，验收场景仅供后续评审。下一项仍是记录独立试用者完成演示、SQL 制作与客户端接入的耗时和障碍。

## 2026-12-18 · 十分钟独立试用材料

**本地 PR 草稿 · 让新手从接入走到业务判断。** [参与者任务卡](10-First-Trial.md)包含指南、清单与答卷，[观察验收表](10-Trial-Review.md)单独保留标准答案、计时规则和观察记录。[路线图](03-roadmap.md#近期研发顺序)已链接两份材料。只发任务卡，主试用首选第三方 Agent 的 MCP 路线，REST 单独统计。安装准备和 SQL 制作分别计时。

**技术预演。** 先执行 `uv sync --locked` 和 `uv run --locked python tools/ci.py`，147 项通过，参考及内核各 24/24、库存变体 3/3。另取独立源码副本，以缓存执行 `uv sync --locked --no-dev`，按任务卡运行 `PYTHONPATH=src .venv/bin/python -m dpr demo`，确认六行输出没有直接提供两道站点查询的答案。逐段执行任务卡的 REST 命令，成功检索、读取参数和查询两站，分别返回 HTTP 200 和 409。临时 OpenCode 2.5.1 配置采用接入指南中的演示启动参数，在本机用 Ollama 和 qwen3.8:27b 运行 `opencode run --standalone --format json --model ollama/qwen3.8:27b "任务卡中的完整问题"`，一次检索、一次描述、两次站点查询和最终解释符合预期。命令耗时 56.13 秒，仅代表本机 Agent 调用。两条路线均使用合成数据，未变更常用客户端配置、运行时代码、协议或依赖。

**限制与下一步。** 尚未邀请或测量真实参与者，十分钟目标待验证。按观察表先做三次独立试用，保留失败和求助记录。没有足够证据前不根据自动化速度判断首次使用体验。未对外发送、提交或发布。
