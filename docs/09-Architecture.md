# DatumPact 工程架构

本仓库按职责拆分 Python 子包，一次检出即可运行。DPS 是数据产品交付格式，Runtime 负责执行，Studio 负责制作和治理。发行名和 MCP 服务名沿用 `datumpact-runtime`，命令仍为 `python -m dpr`。

## 一次正式查询

```mermaid
flowchart TD
    Client[应用或 Agent] --> REST[REST / MCP]
    UI[Studio 浏览器] --> Console[本机控制台 API]
    Console --> Workspace[Studio 工作区与成员权限]
    Workspace --> Service
    REST --> Service[Runtime Service]
    Service --> Host[Host 解析当前版本与绑定]
    Host --> DPS[契约校验与 Plan]
    Service --> Executor[共享执行器]
    Trial[CLI 试跑与隔离预览] --> Executor
    Executor --> Policy[参数、日期、身份和范围检查]
    Policy -->|允许| Reader[只读会话]
    Reader --> SQLite
    Reader --> MySQL
    Reader --> Doris
    Service --> Events[脱敏追踪与范围健康]
```

1. 宿主解析身份并固定产品版本，校验制品摘要和宿主绑定。Studio 个人授权只能缩小宿主允许的范围。
2. 执行器先检查日期、参数和授权。通过后才获取读会话，在同一截止时间内依次验证批次清单、质量规则和输出。失败响应不含 `data`。
3. SQLite 使用只读快照，MySQL 使用只读一致性事务，Doris 在受支持的形状下合并为一次扫描。不同连接器共用判定逻辑。
4. 正式调用写入脱敏事件。健康查询读取与产品、版本、绑定和参数匹配的观测，不触发业务查询。

## 改动放在哪里

| 路径 | 职责及边界 |
|---|---|
| [contracts](../src/dpr/contracts/) | DPS 文件、ZIP、Schema、SQL 校验与 Plan。仅编译和校验，不读取宿主授权。 |
| [connectors](../src/dpr/connectors/) | 绑定格式、连接、只读保护、探测、超时和清理。驱动由宿主指定。 |
| [runtime](../src/dpr/runtime/) | 授权、执行、版本目录、试跑与部署、消费服务和脱敏事件。没有 Studio、协议框架或模型依赖。 |
| [authoring](../src/dpr/authoring/) | 解析输入、制作 DPS、打包和隔离预览。手工编辑与辅助建议复用同一草案编译路径。 |
| [assistant](../src/dpr/assistant/) | 离线规则、受限意图与可选本机 Provider。只提出未确认的草案，不能直接发布。 |
| [studio](../src/dpr/studio/) | 工作区、草稿、场景测试、版本评审、监控与团队权限。 |
| [api](../src/dpr/api/) | REST、MCP 和独立的本机控制台接口。消费端仅使用 Runtime Service。 |
| [cli](../src/dpr/cli/) 与 [web](../src/dpr/web/) | 命令路由和浏览器静态资源。接口层不决定业务结果。 |

[demo.py](../src/dpr/demo.py) 只绑定内置合成示例。[acceptance.py](../src/dpr/acceptance.py) 保留独立验收入口，接收宿主拥有的连接。旧的 `dpr.loader`、`dpr.executor`、`dpr.console` 等模块继续导出原有对象。新代码直接从所属子包导入。

## 扩展与验证

新增读源时在连接器层实现 [Reader](../src/dpr/connectors/base.py) 的 `probe` 和 `read`，显式限制宿主配置并验证全部语句。测试应覆盖越权时零连接、同一请求的快照一致性、超时释放、驱动异常脱敏和未知配置拒绝。产品包与请求都不能注册驱动或提交连接串。

从仓库根目录运行以下检查。完整验收顺序、可选实验和限制见[交付记录](STATUS.md)。

```sh
uv sync --locked
PYTHONPATH=src uv run --locked python -m unittest tests.test_modules -v
uv run --locked python tools/ci.py --m1
```

[模块测试](../tests/test_modules.py) 验证依赖方向、独立进程加载、入口兼容与连接清理。[架构决策](decisions/0002-modules.md) 说明兼容边界。
