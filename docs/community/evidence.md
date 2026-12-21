# 本地复核记录 · 2026-12-21

基准为 `899bd1d`（0.2.0a2），macOS 26.5 arm64、Python 3.12.12、uv 0.11.18。在源码根目录执行 `uv sync --locked`。以下是发起任务前实测的输入和输出摘要。均使用内置合成数据、临时目录、回环或 stdio。省去随机端口、标识和路径。没有修改产品、夹具、测试或基线。

## E1 · 无效端口会初始化 Studio 工作区

```sh
trial="$(mktemp -d)"
uv run --locked datumpact-runtime console --no-open --workspace "$trial/studio" --port 65536
echo "$?"
test -f "$trial/studio/consumer.key" && echo "workspace initialized"
```

在另一新目录改用 `-1`，结果相同。两个输入均无 stdout。以下依次是 stderr 末行、退出码、文件存在性检查结果。

```text
dpr: error: invalid or unavailable local state, configuration or input
2
workspace initialized
```

只检查文件是否存在，勿读取或提交密钥。验证后仅清理本次新建的临时目录。用临时令牌运行 `serve --demo --port 65536` 和 `--port -1` 也都退出 2，报同一错误。对照 `--port 0`，两个入口都能在系统分配的端口启动。见 [CLI](../../src/dpr/cli/main.py) 的 arguments / main 与 [Studio](../../src/dpr/api/console.py) 的 serve，现有流程在 bind 之前打开工作区。

另测 [#5](https://github.com/kufeng76/datumpact/issues/5) 的两个条件。保持一个 `console --no-open --port 0` 运行，第二个实例分别用不同工作区加首个实例的端口、相同工作区加端口 0。两次都退出 2，末行同上。只能通过控制变量定位原因。此处并未证明文档中已存在完整恢复演练。

## E2 · 标签与检索

同一提交分别启动 `serve --demo --port 0` 和 `mcp --demo`。独立临时宿主，各用默认合成授权。比较 GET /v1/products 的 q 和 search_products 的同名参数，逐项比较整个 REST JSON 与 MCP structuredContent，11 组均相同，HTTP 200、业务 OK，MCP 无工具错误。

| 输入（逗号分隔的词逐个查） | 两边的 products |
|---|---|
| 省略 q | project.overdue_count、traffic.station_daily_volume |
| traffic, TRAFFIC, 通行车次 | 仅 traffic.station_daily_volume |
| 收费站, 交通运营, 通行量 | 空列表 |
| 延期 | 仅 project.overdue_count |
| 项目交付, 日快照 | 空列表 |
| absent | 空列表 |

[收费站](../../examples/station-volume/product.odps.yaml)和[项目](../../examples/project-overdue/product.odps.yaml)的顶层 tags 确实包含这五个未命中的词。“延期”也在用途里，单测它无法证明标签检索。现有 [MCP 说明](../../src/dpr/api/mcp_server.py)、[M2 说明](../04-M2.md)与[共享服务](../../src/dpr/runtime/service.py)均只覆盖名称和用途。[编译计划](../../src/dpr/contracts/model.py)没有独立标签字段。[Studio 目录](../../src/dpr/web/studio.js)另有本地筛选，未把它算作协议检索。结论为发现能力缺口，需评审标签可见性及匹配语义。

### 复查 REST 与 MCP

在根目录执行。下面只读检索，使用一次性令牌，不展示原始返回。观察 q 的实际结果即可。

```sh
uv run --locked python - <<'PY'
import asyncio, json, os, secrets, selectors, subprocess, sys
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def compare(url, token):
    host = StdioServerParameters(command=sys.executable, args=["-m", "dpr", "mcp", "--demo"])
    http = build_opener(ProxyHandler({}))
    async with stdio_client(host) as pipes, ClientSession(*pipes) as session:
        await session.initialize()
        for q in [None, "traffic", "TRAFFIC", "通行车次", "收费站", "交通运营", "通行量",
                  "延期", "项目交付", "日快照", "absent"]:
            args = {} if q is None else {"q": q}
            req = Request(url + "/v1/products?" + urlencode(args),
                          headers={"Authorization": "Bearer " + token})
            with http.open(req, timeout=5) as r:
                row = json.load(r)
            rpc = await session.call_tool("search_products", args)
            print(q, r.status, row["status"], [p["product"] for p in row["products"]],
                  not rpc.isError and row == rpc.structuredContent)

token = secrets.token_urlsafe()
cmd = [sys.executable, "-m", "dpr", "serve", "--demo", "--port", "0"]
with subprocess.Popen(cmd, env=dict(os.environ, DPR_TOKEN=token),
                      stdout=subprocess.PIPE, text=True) as proc:
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout, selectors.EVENT_READ)
            if not sel.select(15):
                raise TimeoutError("demo startup")
        url = json.loads(proc.stdout.readline())["url"]
        asyncio.run(asyncio.wait_for(compare(url, token), 30))
    finally:
        proc.terminate()
        proc.wait(timeout=10)
PY
```

## E3 · 参数边界

对 E2 的带认证 GET 分别附加下列原始查询串，结果如下。现有 [Rest.test_authorized_discovery](../../tests/test_transports.py) 有正常、无结果和权限对照，重复字段仅在 health 路径有相似测试。行为正确，缺搜索入口的回归用例。

| 查询串 | HTTP / status | 其他字段 |
|---|---|---|
| `?q=traffic&q=project` | 400 / INVALID_ARGUMENT | 仅 mode，无 products 或 data |
| `?q=traffic&extra=1` | 400 / INVALID_ARGUMENT | 仅 mode，无 products 或 data |
| `?q=` | 200 / OK | mode 和两个可见产品 |

另用 `uv run --locked datumpact-runtime demo project.overdue_count --params '[]'`，替换为 `null`、`"sample"`、`12`，均退出 2，提示 `expected a JSON object`。重复 dept 键也退出 2，提示 `invalid JSON request`。[既有测试](../../tests/test_m2_review.py)已检查重复键。未把正确拒绝登记成缺陷。

## E4 · 现有任务的验证范围

- #2　对照[两份任务卡](../10-First-Trial.en.md)，执行英文卡的 demo 和 REST 查询块，服务改用端口 0 并代入实际地址。六行演示、检索和描述成功，两个查询分别为 200、409，服务正常停止，清除临时令牌。试用卡仍留白。未计入独立参与者。
- #3、#4、#8、#11　按 [M2](../04-M2.md#用-rest-复核) 的查询格式，在 E2 的宿主上分别对两个产品使用其描述中的日期与范围字段，业务日 2026-12-16。另以 MCP query_product 复核，各行 status 和 data 的有无及值一致。只汇总下表，不保留响应明细。

| 范围 | HTTP | status | data |
|---|---:|---|---|
| D06 | 200 | OK | overdue_count = 0 |
| D04 | 409 | NOT_READY | 无 |
| D03 | 422 | CHECK_FAILED，rule 为 reconcile | 无 |
| S001 | 200 | OK | vehicle_count = 3 |
| S002 | 200 | OK | vehicle_count = 0 |
| S005 | 409 | NOT_READY | 无 |
| S009 | 403 | FORBIDDEN | 无 |

- `uv run --locked python tools/client.py --help` 仅提供 `{rest,mcp}` 两个模式。[现有客户端](../../tools/client.py)自行起停宿主。测试 `tests.test_external.Client.test_outside_checkout` 在仓库外运行两种模式，覆盖四个部门。未验证独立连接既有宿主，也未重跑第三方模型。
- 英文 Studio　[迁移指南](../sql-migration.md)的订单段仍用中文按钮名，[界面词表](../../src/dpr/web/i18n.js)已有英文。运行 `uv run --locked python tools/tour/check_english.py` 通过，浏览器实际点击了 New product、Parse SQL、Confirm mapping 等英文控件。该脚本使用收费站模板，不验证订单段文案。订单数据另由 `tests.test_orders_trial` 验证。
- 局部复测 `uv run --locked python -m unittest tests.test_trial tests.test_demo_clients tests.test_transports tests.test_external tests.test_cli tests.test_adoption tests.test_builder tests.test_first_run tests.test_orders_trial` 通过 41 项。未执行任何尚待贡献的测试。
