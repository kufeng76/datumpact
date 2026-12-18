# 已有业务 SQL，值得接入数契吗？

[首页](../README.zh-CN.md) · [English](sql-migration.md) · [按你的工时估算](https://kufeng76.github.io/datumpact/assess.html?lang=zh) · [看 2 分 11 秒实录](https://kufeng76.github.io/datumpact/?lang=zh#migration) · [字幕](media/migration.zh-CN.srt)

假设日报、管理后台和 AI 助手都要查门店支付订单数。下月开始排除退款，你要去几个地方找 SQL、改过滤条件、核对结果？**如果每个应用各存一份 SQL，先拿一个经常变更的指标试接。** 如果大家已经调用同一服务，或只有一份很少变化的报表，保留现有实现可能更省工。

![四个应用各自维护 SQL 和检查，或通过 REST 和 MCP 共享一个产品](media/reuse.zh-CN.svg)

## 先判断能否试跑

[接入评估页](https://kufeng76.github.io/datumpact/assess.html?lang=zh)只问查询形态、范围、清单和数据源，在浏览器内计算。可直接打开本地 `docs/media/assess.html` 切换中文。无需粘贴 SQL，不上传数据。选项只能帮助初筛，实际兼容性以向导试跑为准。

| 你手上的条件 | 下一步 |
|---|---|
| 单表 SQLite `COUNT(*)`，一个日期、一个授权范围、一个非负整数结果 | 用下面的合成样本试跑，再核对自己的过滤条件能否表达 |
| 日期和门店写死，或授权边界不清 | 先确认业务日和谁能查哪些门店，再引入两个命名参数。参数本身不授予权限 |
| 缺少独立清单 | 请上游按日期和范围提供发布状态和应到行数。用同一批明细反算会掩盖漏数 |
| JOIN、分组、SUM、动态 SQL 或存储过程 | 超出当前向导范围。可评估上游预处理成本，无法保持原口径时继续用原服务 |
| 需要直连真实数据库 | 向导使用本机 SQLite。MySQL 与 Doris 另有[实验路径](06-M4.md)，演示不覆盖生产部署 |

## 一条订单 SQL 要改多少

[原查询](../examples/wizard/orders/original.sql)里有两个固定值。换成[可试跑的 SQL](../examples/wizard/orders/v1.sql) 后，支付条件、表名和输出名都保留。

![固定日期和门店替换为命名参数，保留支付条件](media/order-sql.zh-CN.svg)

```diff
 SELECT COUNT(*) AS order_count
 FROM orders
-WHERE order_date = '2026-12-16'
-  AND store_id = 'S001'
+WHERE order_date = :order_date
+  AND store_id = :store_id
   AND status = 'PAID'
```

**SQL 改两行，接入还需要四方确认。** 用下面的清单记录每一步的实际工时，尤其留意需要其他团队配合的环节。

| 谁负责 | 准备什么 | 如何验收 |
|---|---|---|
| 业务负责人 | 统计日、门店、退款规则和预期结果 | 版本 1.0.0 含已退款订单，四笔中有三笔支付过 |
| 数据工程师 | [表结构](../examples/wizard/orders/schema.sql)、[合成订单](../examples/wizard/orders/rows.csv)、唯一键和[独立清单](../examples/wizard/orders/manifest.csv) | 全批应到 4，实到 4。清单留空时停止报数 |
| 平台维护者 | 绑定访问范围、核对产品包、审核发布、准备回滚 | 只授权允许的范围，审核前客户端不能查到新版本 |
| 应用开发者 | 绑定消费凭据，处理状态、版本和追踪 ID，验证每个入口 | 只使用 `OK` 的 `data`。缺清单或对账失败时显示暂缺 |

## 跟着向导做一次

在 macOS 或 Linux 上准备 Git、Python 3.11+ 和 [uv](https://docs.astral.sh/uv/)。首次同步需要包索引或缓存。已有源码时从仓库根目录执行最后两行。仅使用合成数据，不要输入真实凭据或客户数据。

```sh
git clone https://github.com/kufeng76/datumpact.git
cd datumpact
uv sync --locked --no-dev
PYTHONPATH=src .venv/bin/python -m dpr console
```

1. 在新工作区点击「新建数据产品」→「收费站通行量」。借用模板的模拟授权范围 S001–S007，将 S001 当作门店。实际接入需要宿主单独绑定授权。
2. 填入 `orders.valid_count`、`1.0.0` 和「已支付订单数（含退款）」。用[订单目录](../examples/wizard/orders)中的 `v1.sql` 和 `schema.sql` 内容替换模板查询和表结构，点击「解析 SQL」。
3. 先填 `rows.csv`，最后填 `manifest.csv`。改表结构会清空两者，改样本会清空清单。点击「确认字段映射」。日期为 DATE，门店为 TEXT，CSV 表头顺序与表结构一致。更多限制见[向导说明](05-M3.md)。
4. 唯一键填 `order_id`，就绪状态用 `PUBLISHED`，确认 `2026-12-16` 和 `S001`。勾选「口径与依据已确认」并「验证并试跑」。四条中 O004 未支付，O003 支付后退款，结果应为 **3**。
5. 可先导出草案。核对 SQL 和映射后点击「审核发布」，勾选「已审核当前版本」并「确认发布」。在「接入示例」查看 REST 和 MCP。继续[升级和回滚](version-reuse.zh-CN.md)，结束时按 Ctrl+C。已登记版本不能覆盖，再练习时用新的 `--workspace` 路径。

**反向验证**　在第 3 步留空清单，试跑应为 `NOT_READY`。把清单应到数从 4 改成 3，应为 `CHECK_FAILED`。两种情况都没有 `data`。恢复 4 并重新试跑后再发布。向导无法证明清单来源独立，这需要上游保证。

## 用团队的数字判断收益

[打开工时估算](https://kufeng76.github.io/datumpact/assess.html?lang=zh)。只算未来投入，已完成的开发工作不用重算。把清单建设、授权和首次审核计入一次性准备，通知与回归测试分摊到每端。已经共用的工作只算一次。

| 示例假设，单位为工时 | 现有方式 | 数契 |
|---|---:|---:|
| 一次性准备 | 0 | 20 |
| 每端接入 | 0 | 2 |
| 每次变更公共工作 | 0 | 2 |
| 每次变更每端验证与改造 | 3 | 0.5 |
| 年度运行维护 | 8 | 12 |

- 首次投入＝一次性准备＋端数 × 每端接入。年度维护＝年度运行维护＋年变更次数 ×（变更公共工作＋端数 × 每端变更工作）。
- 假设 4 个消费端，每年改 6 次。首次投入从 0 增至 28，年度维护从 80 降至 36，首年合计从 **80 降至 64**。若节省均匀，约 7.64 个月收回额外投入。按同一假设，首年再接一端需要 18 或 5 工时。
- 只把现有方式每端每次变更从 3 改成 2，首年就变成 **56 对 64**，引入数契反而多用 8 工时。优先检查团队现有的共用服务能否满足需求。

这些是可替换的假设。试跑耗时不能代表接入工时。建议记录一次真实变更中各角色的工时、等待时间和漏数事件，分别评估。计算器没有给误报风险、基础设施费用或审批等待时间定价。
