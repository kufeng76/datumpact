# DatumPact 开放 Issue 清理报告

2026-12-21 · 本地 `main@899bd1d` · [复现证据](evidence.md) · [社区保护和两周计划](maintenance.md) · [首次贡献入口](../first-contributions.md) · [本地 PR 草稿](pr.md)

只读查询 [GitHub 开放 Issue](https://github.com/kufeng76/datumpact/issues?q=is%3Aissue%20is%3Aopen) 和 [PR](https://github.com/kufeng76/datumpact/pulls?q=is%3Apr)。10 个开放 Issue（#2–#11），均无指派、评论数为 0。检索到 5 个已合并 PR，无开放 PR。此处是核查时的快照，所有处理、标签和英文留言均为建议，未操作远端。

[初版 #1](https://github.com/kufeng76/datumpact/pull/1) 和 [任务索引 #12](https://github.com/kufeng76/datumpact/pull/12) 之后，[#13](https://github.com/kufeng76/datumpact/pull/13) 合入了试用卡、指南、独立演示脚本和测试。[#14](https://github.com/kufeng76/datumpact/pull/14) 与 [#15](https://github.com/kufeng76/datumpact/pull/15) 主要处理版本与下载。以下以实际代码、文档和验收项逐条判断。

## 执行结果 · 2026-12-21

发布前再次核对指派、评论、关联分支和 PR，没有发现认领或冲突。[#2](https://github.com/kufeng76/datumpact/issues/2#issuecomment-7899500309) 和 [#11](https://github.com/kufeng76/datumpact/issues/11#issuecomment-7899499763) 已关闭。维护者已接受 #11 原实测系统版本未记录的限制。#3–#10 在原帖更新。新增 [#16](https://github.com/kufeng76/datumpact/issues/16)、[#17](https://github.com/kufeng76/datumpact/issues/17)、[#18](https://github.com/kufeng76/datumpact/issues/18)、[#19](https://github.com/kufeng76/datumpact/issues/19)。[当前社区任务](../first-contributions.md)按实际开放范围列出。以下保留发布前的判断、建议与草稿作为历史记录，请勿重复发布。

## 建议先处理的四项

### [#2](https://github.com/kufeng76/datumpact/issues/2) · 关闭为已完成

[英文](../10-First-Trial.en.md)和[中文](../10-First-Trial.md)互链，计时、二选一路线、两个站点、超时记录、空表、停服与清理齐全。[test_trial](../../tests/test_trial.py) 比较命令并排除答案。[本轮 REST 复核](evidence.md#e4--现有任务的验证范围)通过。关闭翻译任务不代表已取得独立新手样本。

> The English participant card shipped in #13. Both cards link back, share the timed routes and cleanup steps, and keep the response table blank. The source checks and a local REST run passed. I recommend closing this translation task as complete. Independent first-time feedback is still welcome.

### [#3](https://github.com/kufeng76/datumpact/issues/3) · 部分完成，原帖缩小范围

[英文决策表](../clients.md#rest-decisions)和[中文决策表](../clients.zh-CN.md#rest-判断)已有四行和后续动作。[手工 curl](../04-M2.md#用-rest-复核)只有 D06、D04。[命令指南](../commands.md)与[中文版](../commands.zh-CN.md)仍缺 D03、S009 的可执行路径。四项接口行为均已复核。用 G4 替换原帖，不再要求复制表格。

> The two client guides now cover all four decisions. The linked curl loop still stops at D06 and D04. Please keep this issue for runnable D03 and S009 requests in both command guides and link the existing tables. No API changes or second copy of the table are needed.

### [#8](https://github.com/kufeng76/datumpact/issues/8) · 部分完成，拆出独立进程场景

[tools/client.py](../../tools/client.py) 的 REST 分支使用标准库、临时令牌、回环、超时与契约核对，可在仓库外运行。[test_external](../../tests/test_external.py) 验证了这一点。脚本自行启动同一解释器下的宿主，固定查四个部门，含 D04 时演示仍成功退出。尚不能指定已有服务、单独查询 S009 或区分业务失败与端口关闭。保留原编号，用 H2 承接余项，演示部分记为已完成。

> The current demo already handles discovery, contract checks and a run outside the checkout. It owns its host. Let’s keep #8 for a report process that connects to an existing loopback service, needs only standard Python, and reports one request through documented exit codes. Include pending, denied and closed-port cases. Leave the self-starting demo intact.

### [#11](https://github.com/kufeng76/datumpact/issues/11) · 主体验收已有，补核历史信息后关闭

[M2 顶部](../04-M2.md)已链接[双语指南](../clients.md)。Codex CLI 0.177.3、模型、配置、D06/D04、S009 拒绝、调用与模型措辞、移除配置均有[记录](../STATUS.md)。指南只写 macOS arm64，原帖中文还要求系统版本。请确认历史运行的系统版本，找不到时明确记为未记录，由维护者决定是否接受这一限制再关。不能拿本次机器版本补写历史，也无需再发“第二个客户端”。

> The linked Codex CLI 0.177.3 walkthrough already covers discovery, limitations, D06, D04, S009, model wording and cleanup. The recorded platform is macOS arm64. Can we verify the original OS version from that run? If unavailable, record that limitation explicitly and decide whether to close on the existing evidence. Please avoid duplicating the walkthrough or inferring compatibility from SDK tests alone.

## 其余六项

### [#4](https://github.com/kufeng76/datumpact/issues/4) · 保留，聚焦离线教学

已有 [total 与部门演示](../../tools/client.py)，[站点测试](../../tests/test_trial.py)逐站判断，缺少可离线运行的两站对照及两个方向的未就绪合计。沿用原帖 G5。

> Keep this as a small offline station example. The department client already withholds incomplete totals. The useful addition here is the contrast between a verified zero and an incomplete pair in either order. No live service or new aggregation API is needed.

### [#5](https://github.com/kufeng76/datumpact/issues/5) · 保留文档，分开处理诊断

[双语快速开始](../quickstart.md)提示端口 0，未覆盖双实例与重启。[E1](evidence.md#e1--无效端口会初始化-studio-工作区)显示锁冲突与端口占用末行相同。原帖只写控制变量和恢复。具体错误区分可另议，暂不发题。G1 只处理非法数字。

> Please keep the two-terminal recovery exercise. A busy port and a locked workspace currently print the same generic error. Distinguish them by changing one variable at a time, keep the first server running and verify restart. Do not promise distinct messages or change runtime diagnostics in this docs PR.

### [#6](https://github.com/kufeng76/datumpact/issues/6) · 保留，调整难度

[迁移指南](../sql-migration.md)已说明限制并演示 UPPER。[test_experience](../../tests/test_experience.py) 已测试 JOIN、GROUP BY、SUM 的诊断。剩余工作是双语订单示例、拒绝实测和无法等价改写的条件。需要业务口径判断，移出入门队列。与 G3 错开合并。

> The wizard and tests already diagnose JOIN and GROUP BY. Please focus on two concrete orders examples and explain when upstream preparation would change the count. Keep the supported control and the existing rejection behavior. This requires a Studio run and bilingual review.

### [#7](https://github.com/kufeng76/datumpact/issues/7) · 拆分，先验收后决定是否修复

[播放器检查](../../tools/tour/check_player.py)已有双布局点击、片段定位、卡顿恢复，未见按键和焦点断言。Chrome 与 H.264 环境增加准备成本，建议只留 help wanted。没有证据表明播放器本身存在键盘故障。

> Please start with keyboard and focus coverage in the existing Chrome check. Keep both viewport and language combinations. If a failure is reproducible, share the smallest sequence and open a linked fix for review. A missing assertion alone is not evidence that the player is broken.

### [#9](https://github.com/kufeng76/datumpact/issues/9) · 保留

工作树无 `examples/clients/typescript/` 或相关测试。Python 客户端和 HTTP 决策表无法验证 TypeScript 的外部 JSON 校验。沿用 H3。

> This remains available. We have Python and curl coverage, but no standalone TypeScript consumer. Please propose the example-only Node setup, validate external JSON and cover rejection and timeout paths. Keep the default Python setup and CI unchanged.

### [#10](https://github.com/kufeng76/datumpact/issues/10) · 保留，后排

[可移植性测试](../../tests/portability.py)动态生成入库单变体，[Studio 演练](../studio-tour.md)也用入库单。没有独立盘点差异包与测试。相对首次试用与消费接入，排在后面。

> The generated receipts variant and Studio tour exercise different metrics. A portable stocktake discrepancy package with its own manifest and five outcomes is still useful. Keep this separate from built-in demos, host permissions and the reference tests.

## 推荐队列与英文草稿

标题行作 GitHub 标题，其余内容作正文。全部建议加 `community`，下表只列其余标签。优先顺序仅用于本轮社区运营。P1 先处理首次运行与接入，P2 随后补覆盖与示例。时间为环境就绪后的估计，未做新手计时。

| 草稿 | 发布动作 | 标签建议 | 顺序 | 估计 |
|---|---|---|---|---|
| [G1 · Reject invalid ports](drafts/g1-port.md) | 新建 | good first issue, bug, cli | P1 | 35–60 分钟 |
| [G2 · REST filter tests](drafts/g2-discovery.md) | 新建 | good first issue, tests, REST | P1 | 15–30 分钟 |
| [G3 · English Studio labels](drafts/g3-studio.md) | 新建 | good first issue, documentation, Studio | P1 | 20–40 分钟 |
| [G4 · Four REST decisions](drafts/g4-rest-docs.md) | 更新 #3 | good first issue, documentation, REST | P1 | 35–60 分钟 |
| [G5 · Two-station totals](drafts/g5-total.md) | 更新 #4 | good first issue, examples | P2 | 30–60 分钟 |
| [H1 · Authorized tag search](drafts/h1-tags.md) | 新建，先讨论 | help wanted, enhancement, REST, MCP | P1 | 需跨模块评审 |
| [H2 · Existing-host report](drafts/h2-report.md) | 更新 #8 | help wanted, examples, REST | P1 | 独立进程测试 |
| [H3 · TypeScript client](drafts/h3-typescript.md) | 更新 #9 | help wanted, examples, REST | P2 | 需 Node 环境 |

其余开放项同样保留 community 保护。#5 建议 P2 documentation，#6 P2 documentation，#7 P2 help wanted + accessibility，#10 P2 examples。#11 暂留 documentation 由维护者核对，#2 关闭后移出招募。标签名为建议，未创建标签。旧帖统一移除通用等待段，替换语见[维护方案](maintenance.md)。
