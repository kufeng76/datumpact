# Data Product Specification V0.1
## 部门延期项目统计 · project.overdue_count

**评审草案**　产品 1.0.0 ｜ ODPS v1.1.0 ｜ ODCS v3.2.0 ｜ 本地执行约定 dps/v0.1

一个部门在某个已结束的业务日，还有多少在执行项目已经超过计划结束日？本例把已有 SQL 封装为一个可由日报和 AI 助手共同调用的查询产品。产品、两份契约均处于 draft。人员、批次表、角色、状态值和服务目标为示例，未对公司系统作出事实判断。

### 1　定义边界

| 文件 | 归属 | 唯一职责 |
|---|---|---|
| product.odps.yaml | Bitol ODPS | 定义产品、负责人、适用问题、端口及依赖 |
| contracts/source.odcs.yaml | Bitol ODCS | 约定上游交付的两张逻辑表、粒度与质量条件 |
| contracts/result.odcs.yaml | Bitol ODCS | 约定成功结果的业务字段、角色与服务目标 |
| runtime.yaml | 本地约定 | 将端口和契约绑定到授权、参数、预检、SQL、协议与错误处理 |
| query.sql | 实现 | 唯一的指标计算语句 |
| tests/ 与仓库根目录的 tools/check.py | 示例验证 | 使用模拟数据验证声明和行为 |

**端口设计。** 输入端口对应数据生产方。这里假设同一团队按相同批次发布项目表和对账清单，所以共用一份源契约。若两者由不同团队独立发布，应拆分输入端口和契约。day、dept 是查询参数，归 runtime.requestSchema 管理。输出端口代表一种逻辑交付结果。本例 REST 与 MCP 共享它，两者使用相同语义、版本、检查、权限和错误状态。若以后交付项目明细，应另设输出端口并单独评审授权。

**版本与标识。** 产品 UUID、两份契约 UUID 稳定不变。name 是平台内唯一的查询名。标准 apiVersion、业务产品 version、端口 version、契约 version 和本地执行约定各自演进。ODPS 通过 contractId 关联契约，outputPorts[].inputContracts 记录上游契约 ID 及版本。runtime 单独锁定契约文件与版本。示例均为 1.0.0 只是起点。若把当天到期改判为延期，应升产品及受影响的输出契约主版本，保留旧版迁移期。仅语句优化且输出不变可以只升实现所属产品的修订版本。

**发布日期前的约定。** 仅允许在验证环境显式试跑草案。生产发布前须由源数据负责人确认批次语义、业务负责人确认口径和时效、技术负责人验证授权与性能。发布时冻结 SQL、依赖版本和契约，生成不可变制品。执行者只能调用已发布版本。上游契约不兼容时停止该版服务，修复后重新验证。

### 2　先判断能否给出数字

1. 从可信身份上下文获得调用者、角色和有效部门范围。代理调用取用户与服务账号权限交集。仅有机器身份时用单独授予的服务范围。参数不能授予权限。未绑定身份时拒绝访问。
2. 将相对日期转换为 Asia/Shanghai 的绝对日期，验证日历日期、已结束自然日和单一部门。仅接受声明的两个参数。正式库中业务日和计划日应为真实 DATE 类型。
3. 在同一只读一致性快照中检查部门日清单、执行质量 SQL 并计算结果。若底层不能提供一致快照，应按不可变批次号固定所有读取，做不到时不提供正式数值。
4. 清单缺失或尚未 READY 时返回 NOT_READY。清单重复、期望行数非法、实到不符、项目重复或关键字段缺失时返回 CHECK_FAILED。上游缺少独立清单时需先实现等价的就绪与对账依据，无法核实的结果不得标为通过。
5. 检查单行、字段名称和非负整数。只有 OK 可以携带 data。异常不得用零、旧值或空数组代替。运行记录保留请求标识、主体、参数范围、版本、耗时、检查结论和状态。
6. 07:00 表示次日就绪目标。迟到会产生服务违约记录，数据补齐并通过校验后可查询。P95 目标 2 秒与单请求超时 5 秒分别用于运营度量与请求中止。两者均为拟议配置。

**为什么保留 COUNT(*)？** 正确性依赖同部门同日每个项目仅有一行。重复数据应先暴露给生产方。改成 COUNT(DISTINCT project_id) 会掩盖重复记录之间的状态冲突。对账与唯一性通过也不能证明每条业务事实真实或状态映射正确，仍需源系统保证快照合法，抽样对照项目明细。不同日期的存量不能直接相加。

### 3　接口约定与示例

REST 请求为 POST /v1/products/project.overdue_count/query。下方是请求体，身份从服务端认证上下文取得。

```json
{"day":"2026-12-16","dept":"D01"}
```

MCP 的 query_product 工具接收下方 arguments。适配器取出 parameters 后执行同一套检查。HTTP 状态只用于 REST，MCP 的结构化结果沿用相同业务状态。

```json
{"product_id":"project.overdue_count","parameters":{"day":"2026-12-16","dept":"D01"}}
```

成功示例。输出契约约束 data 内的业务对象。外层为本地协议，status 和 trace_id 始终存在，成功时还要附带产品、版本、统计范围和检查结果。

```json
{
  "status":"OK",
  "trace_id":"demo-001",
  "product":"project.overdue_count",
  "version":"1.0.0",
  "scope":{"day":"2026-12-16","dept":"D01"},
  "quality":{"status":"passed"},
  "data":{"overdue_count":2}
}
```

未就绪示例。失败不得带 data，身份校验失败也不透露数据源详情。

```json
{"status":"NOT_READY","trace_id":"demo-002","message":"指定业务日的数据尚未就绪。"}
```

| 状态 | REST | 消费者行为 |
|---|---:|---|
| OK | 200 | 使用本次统计值，注明日期和部门 |
| INVALID_ARGUMENT | 400 | 更正参数或先澄清 |
| UNAUTHENTICATED / FORBIDDEN | 401 / 403 | 完成认证或申请授权 |
| NOT_READY | 409 | 提醒数据尚未就绪，稍后重试 |
| CHECK_FAILED | 422 | 说明暂不可用，联系负责人核对 |
| OUTPUT_INVALID | 500 | 结果不合约，停止引用并告警 |
| SOURCE_UNAVAILABLE / TIMEOUT | 503 / 504 | 有限重试，保留追踪标识 |

### 4　复现与交付范围

从 datumpact-runtime 根目录运行，使用 Python 3.11+ 和 uv。

```bash
uv sync --locked
uv run --locked python tools/check.py
```

校验器使用随包保存的两份官方 JSON Schema 进行本地校验，核对部分端口、版本和规则引用，再用 SQLite 内存表执行预检与指标 SQL。固定测试日期为北京时间 2026-12-17，模拟身份可访问 D01 至 D08。本产品 15 个案例包含零值、批次不完整、关键字段缺失、未认证、越权和异常输出。最后一个用例在校验前主动注入负值。

本包提供完整示例定义和离线验证器。未实现线上身份接入、真实 MySQL/Doris 驱动、生产隔离与限时执行、审计持久化、SLA 采集、管理端口或 REST/MCP 服务器。源表和 batch 为模拟结构。生产接入需核对日期类型、部门编码、枚举、字符比较方式和快照隔离。SQL 中命名参数由适配器绑定，禁止使用字符串拼接。离线脚本仅用于本包受信样例，不用于运行外部上传的产品。

### 5　依据与本地扩展

- Jean-Georges Perrin，《Building Data Products》，原书 PDF 第 13 页、第 2 章示例 2-5、第 3 章第 84–85 页、第 6 章第 160–162 页、第 11 章第 310–312 页。示例 2-5 中的输入依赖引用按固定版本 Schema 补齐 version，输入端口说明写入上游契约。
- Bitol [ODPS v1.1.0 JSON Schema](https://raw.githubusercontent.com/bitol-io/open-data-product-standard/v1.1.0/schema/odps-json-schema-v1.1.0.json) 与 [ODCS v3.2.0 JSON Schema](https://raw.githubusercontent.com/bitol-io/open-data-contract-standard/v3.2.0/schema/odcs-json-schema-v3.2.0.json)。仓库 schemas 目录含原始 Schema 与各自 Apache 2.0 许可。
- QueryBinding、请求参数绑定、按部门按日期执行 ODCS 质量查询、状态码和双协议映射均为本地约定。端口 type 和 managementPorts.channel 的含义由本示例指定。Schema 校验只检查文件结构，业务口径与生产可用性需独立验证。

## 附录　数据产品完整定义

以下文件与示例包一致。执行测试请使用 ZIP 中的验证器与随附的官方 Schema。

### 产品与端口

`product.odps.yaml`

```yaml
apiVersion: v1.1.0
kind: DataProduct
id: 5830b631-0848-43b7-8025-fccbb13b95b7
name: project.overdue_count
version: 1.0.0
status: draft
domain: project
type: consumerAligned
tags: [项目管理, 延期项目, 项目交付, 日快照]
description:
  purpose: 部门延期项目统计。返回一个部门在指定业务日结束时仍在执行且计划结束日已过的项目数。
  usage: 用于交付日报和项目例会。由调用方提供业务日期与部门编码。
  limitations: 仅支持已结束的北京时间自然日。当天到期不算延期。无法提供项目清单、原因或预测。
team:
  name: 交付服务中心（示例）
  members:
    - {username: demo-owner, role: owner}
    - {username: demo-engineer, role: dataEngineer}
context:
  instructions: 用 Asia/Shanghai 解析相对日期。按授权范围确定部门，存在多个候选时先澄清。回答时带上统计日期和部门。
  verifiedStatements:
    - question: 昨天我们部门有几个仍在执行的延期项目？
    - question: 截至 2026-12-16，D01 有多少个未完结的在执行逾期项目？
  constraints:
    - constraint: 仅当 status 为 OK 时引用数值。数据未就绪、检查失败或拒绝访问时不得回答零。
    - constraint: 同一项目可跨天重复出现，不得把每日快照数相加作为期间延期项目数。
inputPorts:
  - name: dailySnapshot
    version: 1.0.0
    contractId: 391a907a-7a46-4613-bbc4-e5085a15d4a1
outputPorts:
  - name: overdueCount
    version: 1.0.0
    type: query
    description: 每次成功请求输出一个部门在一个业务日的延期项目数。
    contractId: c4e217a8-aa3e-49d0-80d8-fad34ac38e3a
    inputContracts:
      - {id: 391a907a-7a46-4613-bbc4-e5085a15d4a1, version: 1.0.0}
managementPorts:
  - {name: describe, content: discoverability, type: rest, channel: /v1/products/project.overdue_count}
  - {name: health, content: observability, type: rest, channel: /v1/products/project.overdue_count/health}
```

### 上游项目快照与批次契约

`contracts/source.odcs.yaml`

```yaml
apiVersion: v3.2.0
kind: DataContract
id: 391a907a-7a46-4613-bbc4-e5085a15d4a1
name: project.daily_snapshot
version: 1.0.0
status: draft
domain: project
team:
  name: 项目系统数据团队（示例）
  members: [{username: demo-source-owner, role: owner}]
description:
  purpose: 同一发布批次的项目日快照与部门对账清单。
  limitations: 清单由源系统独立提供，必须与快照一致发布。按目标表反算期望行数不能证明到齐。
schema:
  - name: project_daily
    logicalType: object
    physicalType: table
    dataGranularityDescription: 每个自然日、部门、项目恰好一行。项目当日归属一个部门。
    properties:
      - {name: snapshot_date, logicalType: date, required: true, primaryKey: true, primaryKeyPosition: 1, description: 北京时间业务日}
      - {name: dept_id, logicalType: string, required: true, primaryKey: true, primaryKeyPosition: 2, description: 所属部门编码}
      - {name: project_id, logicalType: string, required: true, primaryKey: true, primaryKeyPosition: 3, description: 项目唯一编码}
      - {name: status, logicalType: string, required: true, description: 仅 ACTIVE 表示仍在执行。本例另有 DONE 和 PAUSED。}
      - {name: planned_end_date, logicalType: date, required: false, description: 日快照中的计划结束日，ACTIVE 项目必填。}
    quality:
      - id: validProject
        type: sql
        dimension: conformity
        description: 当日该部门的项目编码、状态与在执行项目的计划日期符合约定。
        query: |
          SELECT COUNT(*) FROM project_daily
          WHERE snapshot_date = :day AND dept_id = :dept
            AND (project_id IS NULL OR TRIM(project_id) = ''
              OR status IS NULL OR status NOT IN ('ACTIVE','DONE','PAUSED')
              OR (status = 'ACTIVE' AND planned_end_date IS NULL))
        mustBe: 0
      - id: uniqueProject
        type: sql
        dimension: uniqueness
        description: 同一部门同日无重复项目。
        query: |
          SELECT COUNT(*) - COUNT(DISTINCT project_id) FROM project_daily
          WHERE snapshot_date = :day AND dept_id = :dept
        mustBe: 0
      - id: reconcile
        type: sql
        dimension: completeness
        description: 仅在清单就绪后核对。实到行数减去源端应到行数必须为零。
        query: |
          SELECT (SELECT COUNT(*) FROM project_daily
                   WHERE snapshot_date = :day AND dept_id = :dept)
               - (SELECT expected_rows FROM batch
                   WHERE snapshot_date = :day AND dept_id = :dept)
        mustBe: 0
  - name: batch
    logicalType: object
    physicalType: table
    dataGranularityDescription: 一个部门每天一条发布清单，即使当天无项目也要发布。
    properties:
      - {name: snapshot_date, logicalType: date, required: true, primaryKey: true, primaryKeyPosition: 1}
      - {name: dept_id, logicalType: string, required: true, primaryKey: true, primaryKeyPosition: 2}
      - {name: state, logicalType: string, required: true, description: READY 表示源端发布完毕。}
      - name: expected_rows
        logicalType: integer
        logicalTypeOptions: {minimum: 0, format: i64}
        required: true
        description: 源端独立统计的该部门全部项目数，含非在执行项目。
slaProperties:
  - {property: frequency, value: 1, unit: d, driver: operational, description: 每日一次}
  - {property: availability, value: '07:00', driver: operational, description: 目标为业务日次日北京时间 07 点前发布，迟到后通过校验即可使用。}
```

### 输出数据契约

`contracts/result.odcs.yaml`

```yaml
apiVersion: v3.2.0
kind: DataContract
id: c4e217a8-aa3e-49d0-80d8-fad34ac38e3a
name: project.overdue_count.result
version: 1.0.0
status: draft
domain: project
team:
  name: 交付服务中心（示例）
  members: [{username: demo-owner, role: owner}]
description:
  purpose: 定义成功响应中 data 对象的业务内容。
  usage: 按部门和日期单次查询，数据通过校验后方可引用。
  limitations: 仅表示当日存量，不表示当日新增。失败时不交付业务对象。
schema:
  - name: overdueCount
    logicalType: object
    dataGranularityDescription: 一个部门、一个业务日，每次成功交付一条统计结果。
    properties:
      - name: overdue_count
        businessName: 延期项目数量
        description: 单位为个。统计在执行且计划结束日早于业务日的项目，不含当日到期、已完成和暂停项目。
        logicalType: integer
        logicalTypeOptions: {minimum: 0, format: i64}
        semanticType: measure
        required: true
        transformSourceObjects: [project_daily]
        transformLogic: COUNT(*)
        transformDescription: 先限定部门和日期并核验唯一性，再按状态和计划日期筛选后计数。
    quality:
      - {id: singleRow, type: library, metric: rowCount, mustBe: 1, dimension: conformity, description: 成功时只允许一行}
roles:
  - role: project_reader
    access: read
    description: 只允许查询身份服务授权的部门。Agent 代表用户调用时取双方权限交集。
slaProperties:
  - {property: latency, value: 2, unit: s, driver: operational, description: 示例目标为每自然月成功查询端到端耗时 P95 不超过 2 秒，尚未压测。}
```

### 本地运行约定

`runtime.yaml`

```yaml
apiVersion: dps/v0.1
kind: QueryBinding
product: {file: product.odps.yaml, id: 5830b631-0848-43b7-8025-fccbb13b95b7, version: 1.0.0}
input: {port: dailySnapshot, contract: contracts/source.odcs.yaml, version: 1.0.0}
output: {port: overdueCount, contract: contracts/result.odcs.yaml, version: 1.0.0}
requestSchema:
  type: object
  required: [day, dept]
  additionalProperties: false
  properties:
    day: {type: string, format: date, description: 北京时间已结束的业务日，YYYY-MM-DD}
    dept: {type: string, pattern: '^[A-Z][A-Z0-9_-]{0,31}$', description: 单个部门编码，示例 D01}
execution:
  connectionRef: project_readonly
  mode: readOnly
  consistency: sameSnapshot
  statement: query.sql
  parameters: [day, dept]
  timezone: Asia/Shanghai
  calendar: closedDaysOnly
  timeoutSeconds: 5
authorization:
  role: project_reader
  scope: dept
  allowedFrom: principal.effectiveDepartments
  default: deny
preflight:
  manifest: |
    SELECT state, expected_rows FROM batch
    WHERE snapshot_date = :day AND dept_id = :dept
  readyState: READY
  checks: [validProject, uniqueProject, reconcile]
  failureMode: block
response:
  dataObject: overdueCount
  checks: [singleRow]
  success: OK
  errors:
    INVALID_ARGUMENT: 400
    UNAUTHENTICATED: 401
    FORBIDDEN: 403
    NOT_READY: 409
    CHECK_FAILED: 422
    OUTPUT_INVALID: 500
    SOURCE_UNAVAILABLE: 503
    TIMEOUT: 504
  onError: omitData
transports:
  rest: {method: POST, path: /v1/products/project.overdue_count/query}
  mcp: {tool: query_product, product_id: project.overdue_count, requestField: parameters}
audit:
  record: [trace_id, principal_id, product_id, product_version, day, dept, status, duration_ms]
  exclude: [credentials, raw_rows]
```

### 指标查询

`query.sql`

```sql
SELECT COUNT(*) AS overdue_count
FROM project_daily
WHERE snapshot_date = :day
  AND dept_id = :dept
  AND status = 'ACTIVE'
  AND planned_end_date < :day
```

### 模拟数据

`tests/fixture.sql`

```sql
-- 测试库刻意不加唯一约束，以模拟异常导入。
CREATE TABLE project_daily(snapshot_date DATE, dept_id TEXT, project_id TEXT, status TEXT, planned_end_date DATE);
CREATE TABLE batch(snapshot_date DATE, dept_id TEXT, state TEXT, expected_rows INTEGER);
INSERT INTO project_daily VALUES
 ('2026-12-16','D01','A','ACTIVE','2026-12-15'),
 ('2026-12-16','D01','B','ACTIVE','2026-12-10'),
 ('2026-12-16','D01','C','DONE','2026-12-10'),
 ('2026-12-16','D01','D','ACTIVE','2026-12-16'),
 ('2026-12-16','D01','E','PAUSED','2026-12-10'),
 ('2026-12-15','D01','F','ACTIVE','2026-12-10'),
 ('2026-12-16','D02','G','ACTIVE','2026-12-20'),
 ('2026-12-16','D03','H','ACTIVE','2026-12-10'),
 ('2026-12-16','D05','I','ACTIVE',NULL),
 ('2026-12-16','D08','J','ACTIVE','2026-12-10'),
 ('2026-12-16','D08','J','ACTIVE','2026-12-10');
INSERT INTO batch VALUES
 ('2026-12-16','D01','READY',5),
 ('2026-12-16','D02','READY',1),
 ('2026-12-16','D03','READY',2),
 ('2026-12-16','D05','READY',1),
 ('2026-12-16','D06','READY',0),
 ('2026-12-16','D07','LOADING',0),
 ('2026-12-16','D08','READY',2);
```

### 验收用例

`tests/cases.yaml`

```yaml
- {name: 只统计本部门当日的两条在执行逾期项目，排除到期日当天和其他状态, dept: D01, status: OK, count: 2}
- {name: 有项目但无延期, dept: D02, status: OK, count: 0}
- {name: 应到与实到不符, dept: D03, status: CHECK_FAILED, rule: reconcile}
- {name: 清单缺失, dept: D04, status: NOT_READY}
- {name: 在执行项目缺计划日期, dept: D05, status: CHECK_FAILED, rule: validProject}
- {name: 空批次已确认, dept: D06, status: OK, count: 0}
- {name: 清单仍在同步, dept: D07, status: NOT_READY}
- {name: 同项目重复, dept: D08, status: CHECK_FAILED, rule: uniqueProject}
- {name: 越权时不披露批次状态, dept: D09, status: FORBIDDEN}
- {name: 没有角色, dept: D01, role: guest, status: FORBIDDEN}
- {name: 未认证, dept: D01, authenticated: false, status: UNAUTHENTICATED}
- {name: 非法自然日, dept: D01, day: '2026-02-30', status: INVALID_ARGUMENT}
- {name: 未结束的业务日, dept: D01, day: '2026-12-17', status: INVALID_ARGUMENT}
- {name: 调用参数不可自带权限, dept: D09, extra: {effectiveDepartments: [D09]}, status: INVALID_ARGUMENT}
- {name: 错误输出被拦截, dept: D01, injectNegativeResult: true, status: OUTPUT_INVALID}
```
