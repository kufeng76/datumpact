# 一次口径升级，三个入口会同时看到什么？

[首页](../README.zh-CN.md) · [English](version-reuse.md) · [接入成本](sql-migration.zh-CN.md) · [看 1 分 44 秒实录](https://kufeng76.github.io/datumpact/?lang=zh#versions) · [字幕](media/versions.zh-CN.srt)

**业务决定从支付订单数中排除退款。** 日报用 REST，助手用 MCP，运营在控制台查数。三个入口都查 `orders.valid_count`，使用同一日期和门店。把过滤条件改在产品里，客户端保留原调用，下一次查询就能看到当前版本。

![版本 1.0.0 查到 3，排除退款后 1.1.0 查到 2，回滚恢复 3](media/order-versions.zh-CN.svg)

## 一条命令复验

需要 macOS 或 Linux、Python 3.11+ 和 uv。[获取源码](sql-migration.zh-CN.md) 后，在仓库根目录运行。首次执行需要包索引或依赖缓存。

```sh
uv run --locked --no-dev python tools/tour/lifecycle.py
```

[脚本](../tools/tour/lifecycle.py)在临时工作区启动本机控制台，试跑合成订单并模拟审核。它用真实 REST、同一个 MCP SDK 会话和控制台查询接口逐次核验，每次打印版本、状态、数量和追踪 ID。结束时清理临时工作区。无需另开控制台、模型或 API Key。

| 动作 | 生效版本 | REST | MCP | 控制台 | 原因 |
|---|---|---:|---:|---:|---|
| 首次发布 | 1.0.0 | 3 | 3 | 3 | O001、O002、O003 支付过 |
| 审核升级 | 1.1.0 | 2 | 2 | 2 | 排除已退款的 O003 |
| 回滚 | 1.0.0 | 3 | 3 | 3 | 再次包含 O003 |

九次查询都应为 `OK`，末行包含 `PASS`。脚本还比较两个版本的请求与输出结构。四条[原始记录](../examples/wizard/orders/rows.csv)始终不变，清单应到数始终为 4，包含未支付的 O004。录屏和动图中的三列为真实响应摘要，便于并排核对。

![三次查询对照，含版本、状态和追踪 ID 前缀](media/versions.gif)

## 手动升级与回滚

1. 在自己的控制台完成[订单接入](sql-migration.zh-CN.md)并发布 1.0.0。自动脚本的临时版本不会留在这里。在「接入示例」保存当前客户端调用，在「查询工作台」确认 3。
2. 「版本管理」→「创建新版本」。保留产品标识，版本改为 `1.1.0`，口径改为「已支付订单数（不含退款）」。对比 [v1.sql](../examples/wizard/orders/v1.sql) 与 [v1_1.sql](../examples/wizard/orders/v1_1.sql)。

```diff
   AND status = 'PAID'
+  AND refunded = 0
```

3. 按原顺序提供相同表结构、样本和清单，确认唯一键 `order_id`、状态 `PUBLISHED` 和原参数。按新口径填写独立业务预期值 `2`。试跑应为 2。此时消费端仍看到旧版 3。核对口径并审核发布，再次查询，应为 1.1.0 的 2。
4. 「版本管理」→「回滚版本」→「确认回滚」，回到「查询工作台」。用原参数重新查询，应为 1.0.0 的 3。回滚要求上一审核版本仍能通过绑定与兼容检查。

若旧页面提示版本变化，点「刷新并重查」。要分角色体验批准前后和回滚后的结果，请[跟做 Studio 团队演练](studio-tour.zh-CN.md)。

## 验证当前控制台的产品

打开「接入示例」→「复制验证命令」。另开终端，在同一仓库根目录执行。以下命令验证默认工作区的订单产品。

```sh
.venv/bin/python tools/tour/query.py --product orders.valid_count --params '{"order_date":"2026-12-16","store_id":"S001"}' --version 1.0.0 --field order_count --expect 3
```

期望末行包含 `PASS REST + MCP 1.0.0 order_count = 3`。生成的命令固定产品版本，防止误验新版。发布 1.1.0 后重新复制，若手动断言数量改用 `--expect 2`，回滚后用 `--expect 3`。可在末尾的 `--` 前添加此选项。只想跟随生效版本时省略 `--version` 和 `--expect`，脚本仍核对产品、契约输出和两端版本。未指定 `--field` 时从生效契约读取字段。无参数默认只查收费站 `sandbox.volume`，不会查找最近发布的产品。

`--product` 和 `--params` 成对使用。自定义工作区与端口可在末尾加 `-- var/my-trial 8888`。脚本从工作区读取消费令牌。命令不包含密钥，分享前仍要检查路径和范围编码。收到 404 时先确认已审核发布、当前工作区和产品名，再检查权限。

## 两个客户端保留什么

REST 使用消费凭据调用 `POST /v1/products/orders.valid_count/query`，请求体保持如下。

```json
{"order_date":"2026-12-16","store_id":"S001"}
```

MCP 初始化后调用 `query_product`，工具参数保持如下。

```json
{"product_id":"orders.valid_count","parameters":{"order_date":"2026-12-16","store_id":"S001"}}
```

两端都先检查 `status`，仅在 `OK` 时读取 `data.order_count`。结果不符时对照 `product`、`version`、参数和 `trace_id`，确认连到同一工作区，检查缓存。命令与权限说明见[快速指南](quickstart.zh-CN.md)。

**上线前仍需确认语义。** 复用省去了逐端改 SQL 的工作，仍要通知消费方、更新指标说明、验证缓存和历史报表。版本切换不会推送结果或重写旧日报。若部分用户需要继续统计含退款订单，或输入输出不兼容，另建产品标识，分批迁移。本例只验证单机合成数据和本机管理员审核流程，未演示跨服务原子切换或生产审批。
