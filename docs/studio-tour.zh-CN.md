# 从已有 SQL 到团队审核，亲手修正一次错误统计

源码版可在登录页和顶栏切换 English，偏好按浏览器来源保存。原 SQL、业务口径、审核意见保持原文。离线辅助仍按下方中文句式解析。v0.2.0a1 发布包和录屏保持中文界面。

[首页](../README.zh-CN.md) · [English](studio-tour.md) · [90 秒实录](https://kufeng76.github.io/datumpact/?lang=zh#studio) · [MP4](media/studio.mp4) · [中文字幕](media/studio.zh-CN.srt)

两张入库单都到了，只有一张已通过。现有 SQL 漏掉过滤条件。先看数契如何拦住错误，再把同一产品交给审核人、业务应用和 Agent。最后模拟一次正式的口径变更和回滚。

| 想验证的价值 | 最短路径 |
|---|---|
| 能否复用自己的 SQL | 先做第 1、2 步。只支持受限 SQLite 单表计数。复杂查询先看[适用性和工时](sql-migration.zh-CN.md) |
| 如何发现算错 | 第 3、4 步体验独立预期和辅助修正。默认离线，不需要模型 |
| 谁可以发布，消费端改多少 | 从第 1 步就选择团队路线，按第 5、6 步提审并在同一工作区重查 |

## 1. 启动一个新的本机工作区

准备 macOS 或 Linux、Python 3.11+、Git 和 uv。在新目录运行。已克隆时只执行最后两行。仅使用合成数据。

```sh
git clone https://github.com/kufeng76/datumpact.git
cd datumpact
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr console
```

- **单人试用**　用管理员会话完成制作，直接审核发布。管理员有此能力，本机演练没有强制双人审批。
- **团队试用**　管理员进入「成员与权限」→「添加成员」，依次签发数据开发、业务审核、平台运维三个密钥。用不同浏览器配置文件或独立浏览器上下文访问 `http://127.0.0.1:8787`，各自输入个人密钥。不要共享管理员带密钥的启动链接。由数据开发操作第 2–4 步。等第 5 步批准产品后，再授权数据消费成员。

## 2. 导入原有查询

进入「Studio 工作台 → 从 SQL 创建」或「新建数据产品 → 从已有 SQL 开始」。两个入口共用预检和建议。为方便对照下文，请显式填 `stock.receipts`，口径为“按仓库和日期统计已通过的入库单”，版本 `1.0.0`。选择模拟范围 S001–S007。

![数据开发的 Studio 工作台](media/studio-start.png)

粘贴[表结构](../examples/wizard/receipts/schema.sql)和[待检查的 SQL](../examples/wizard/receipts/all.sql)。两个输入框分别填写。

```sql
CREATE TABLE receipts (
  received_on DATE NOT NULL,
  warehouse TEXT NOT NULL,
  receipt_id INTEGER NOT NULL,
  phase TEXT NOT NULL
);
```

```sql
SELECT COUNT(*) AS receipt_count FROM receipts
WHERE received_on = :biz_day AND warehouse = :site
```

点「解析 SQL」。标识留空时建议 `sandbox.receipt_count`。依次填[样本](../examples/wizard/receipts/rows.csv)和[上游独立清单](../examples/wizard/receipts/manifest.csv)。修改样本会清空清单。

```csv
received_on,warehouse,receipt_id,phase
2026-12-16,S001,1,OK
2026-12-16,S001,2,HOLD
```

```csv
received_on,warehouse,state,expected_rows
2026-12-16,S001,READY,2
```

点「确认字段映射」，核对 `receipt_id`、`2026-12-16`、`S001`、`READY`。若状态不一致，页面标出清单行号与双方取值。先核实上游约定，不要为了通过检查把等待中的批次视为就绪。

## 3. 先看一次“测试通过但算错了”

留空业务预期值，勾选「口径与依据已确认」并「验证并试跑」。结果为 **2**。九项合成场景核验清单、授权和异常处理，无法判断“已通过”的业务定义。此时不要发布。

![契约测试通过但业务口径尚未核验](media/studio-unchecked.png)

上一步填入独立核定的业务预期 **1**，重新确认试跑。清单仍要求 **2** 条。此时应为 `CHECK_FAILED`，没有数字和发布入口。真实项目应先向业务方取得基准，不要用系统返回值倒填。

## 4. 使用辅助修正

点击「辅助修正 SQL」。离线规则按固定句式工作，直接粘贴下句并「生成建议」。

> 按 received_on 和 warehouse 统计 phase 为 OK 的记录数

核对新增条件 `phase = 'OK'`，确认保留 `biz_day`、`site` 和 `receipt_count`。[手工修正版本](../examples/wizard/receipts/approved.sql)也可以直接使用。若建议换了日期列或范围列，修正会停止，请重新描述需求。模型不会收到原 SQL、样本、清单、预期值或凭据。

![对照原 SQL 和建议，保留调用接口](media/studio-repair.png)

「采用建议」后重新解析、核对字段、确认口径并试跑。原样本、清单和预期值均应保留。看到 **1**、契约测试 **9/9**、业务预期符合，才继续审核。可在测试明细下载报告。

可选本机模型请在启动控制台前按[辅助指南](07-Studio.md#自然语言辅助)配置 Ollama。可用自然语言描述需求。使用前请确认只在本机推理。

## 5. 退回、重提与消费授权

1. 数据开发点击「提交审核」→「确认提审」。审核人进入「审核协作」刷新列表，打开「审核候选」。核对口径、SQL、契约检查和独立预期状态。
2. 可选一次「退回修改」，选原因并填简短意见，例如“请写清待处理单据是否计入”。数据开发刷新「审核协作」，点击「打开退回草稿」，补充口径后重新填样本、清单及独立预期。草稿只保留定义。若草稿已改变，回工作台核对最新版本。重新试跑、提审。
3. 审核人勾选确认并发布。单人路线直接「审核发布」。管理员刷新「成员与权限」，给新消费成员授权 **stock.receipts / S001**。登录该成员应查到 **1**。审核期间请保持服务运行，重启会令待审项失效。
4. 管理员打开该产品「接入示例」→「复制验证命令」。在同一源码目录的新终端执行。下面命令适用于默认工作区和端口，使用宿主的消费令牌。个人成员密钥只用于控制台，成员的范围不会传给 REST 或 MCP。

```sh
.venv/bin/python tools/tour/query.py --product stock.receipts --params '{"biz_day":"2026-12-16","site":"S001"}' --field receipt_count --expect 1
```

保留原控制台运行。此命令跟随生效版本。页面复制的命令会固定当前版本，每次切换后重新复制。可按 [OpenCode 配置](04-M2.md#opencode-接入实测)接入相同工作区，检查真实工具输出字段 `receipt_count`。独立 `--demo` 宿主看不到此产品。

## 6. 同一产品变更一次，再回滚

业务方现在明确要求统计所有已登记单据，包括 HOLD。先通知各消费方。若原有口径还要保留，应另建标识。

数据开发「Studio 工作台 → 继续编辑」原草稿，版本改为 `1.1.0`。管理员单人路线用「版本管理 → 创建新版本」。更新口径并用第 2 步的全部登记 SQL，补齐同样的两份 CSV，按新基准填预期 **2**。确认试跑、提审。先让消费者复查旧值，再审核发布。

![同一产品两次定义与 SQL 的差异](media/studio-diff.png)

| 操作 | 消费会话 | REST 与 MCP |
|---|---|---|
| 1.0.0 已发布，1.1.0 待审 | 1 | `--expect 1` |
| 1.1.0 批准 | 2 | `--expect 2` |
| 平台运维刷新后选中产品，回滚至 1.0.0 | 1 | `--expect 1` |

旧页面发现版本变化会清空结果，点「刷新并重查」。查看「运行监控」中的正式调用、版本与追踪记录。结束时退出成员会话，在控制台终端按 Ctrl+C。生产身份、独立审批、历史报表和缓存仍需团队另行管理。

[团队权限与限制](08-Team.md) · [监控演练](07-Studio.md#m63--运行监控与质量运营) · [订单升级实录](version-reuse.zh-CN.md)
