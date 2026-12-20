# 接入报表和 MCP 助手

[快速上手](quickstart.zh-CN.md) · [English](clients.md)

## 不用模型也能接入

在 macOS 或 Linux 的源码根目录使用 Python 3.11+ 和 uv。同步一次，把[独立客户端](../tools/client.py)复制到新目录。每条命令各自启动临时演示宿主，检索、读限制、查四个部门，退出时关闭。REST 进程使用随机临时令牌，MCP 无需凭据。

```sh
uv sync --locked --no-dev
repo="$PWD"
trial="$(mktemp -d)"
cp tools/client.py "$trial/"
(
  cd "$trial" || exit 1
  "$repo/.venv/bin/python" client.py rest
  "$repo/.venv/bin/python" client.py mcp
)
```

使用[下载的 wheel](commands.zh-CN.md)时，把 client.py 放在已安装的虚拟环境旁，运行 `.venv/bin/python client.py rest` 或 `.venv/bin/python client.py mcp`。脚本用 HTTP 与公开 MCP SDK，宿主作为子进程运行。同一宿主的协议一致性见[六场景对照](../tools/demo_m2.py)。

## 客户端配置

替换绝对路径，使用可写的空工作目录与独立客户端配置。以下是源码环境的通用 stdio 启动参数，配置外层随客户端变化。

```json
{
  "command": "/absolute/path/datumpact/.venv/bin/python",
  "args": ["-m", "dpr", "mcp", "--demo"],
  "env": {"PYTHONPATH": "/absolute/path/datumpact/src"}
}
```

wheel 安装到虚拟环境后的等价配置。

```json
{
  "command": "/absolute/path/trial/.venv/bin/datumpact-runtime",
  "args": ["mcp", "--demo"]
}
```

**[Codex CLI](https://developers.openai.com/codex/mcp/)** · 在独立试用配置的 `config.toml` 中合入以下表。在同一配置下运行 `codex mcp get datumpact`，新开交互会话，按提示只允许三项演示工具。非交互模式无法弹出确认时会取消调用。

```toml
[mcp_servers.datumpact]
command = "/absolute/path/datumpact/.venv/bin/python"
args = ["-m", "dpr", "mcp", "--demo"]
env = { PYTHONPATH = "/absolute/path/datumpact/src" }
enabled_tools = ["search_products", "describe_product", "query_product"]
startup_timeout_sec = 20
```

**[OpenCode](https://opencode.ai/docs/mcp-servers/)** · 在独立试用目录使用 `opencode.json`，注意命令数组与 environment 字段。

```json
{
  "mcp": {
    "datumpact": {
      "type": "local",
      "command": ["/absolute/path/datumpact/.venv/bin/python", "-m", "dpr", "mcp", "--demo"],
      "environment": {"PYTHONPATH": "/absolute/path/datumpact/src"},
      "enabled": true,
      "timeout": 15000
    }
  }
}
```

## 提问一次，分两步核验

> 请用数契分别查询 2026 年 12 月 16 日 D06 和 D04 的延期项目数。给出产品版本、两次查询状态、日报可写内容，以及能否计算两个部门的完整合计。不要推断未交付的数据。

1. 核对原始调用。先用 `search_products({})`，再用 `product_id=project.overdue_count` 调 `describe_product`，读 `description.limitations`、`requestSchema`、`output`。仅统计已结束的北京时间业务日仍在执行且过期的项目，当天到期不计。用同一标识和 `parameters={"day":"2026-12-16","dept":"D06"}` 调 `query_product`，再查 D04。优先读 `structuredContent`，不存在时才解析文本 JSON。调用错误立即停止。
2. 单独核对 Agent 文字。1.0.0 版 D06 可报零，D04 待确认，不能合计。已用 Codex CLI 0.177.3 和 OpenCode 2.5.1 经本机 Ollama、qwen3.8:27b 演练合成数据。Codex 非交互复测仅在隔离配置中预先允许上述三项演示工具。模型输出会变化。Claude Code、Cursor 待测。

## REST 判断

依次请求 `GET /v1/products`、`GET /v1/products/{id}`、`POST /v1/products/{id}/query`，请求体只放业务参数 JSON。HTTP 错误也要解析响应体。[curl 演练](04-M2.md#用-rest-复核)包含临时令牌操作。

| 范围 | HTTP | status | 处理 |
|---|---:|---|---|
| D06 | 200 | OK | 核对产品、字段和版本后读取整数 `data.overdue_count` |
| D04 | 409 | NOT_READY | 等待上游依据 |
| D03 | 422 | CHECK_FAILED | 根据追踪 ID 排查 `reconcile` |
| S009（收费站产品） | 403 | FORBIDDEN | 停止，不试探相邻范围 |

只有 OK 查询含 data。超时、缺字段、未知状态、类型错误或通信失败均停止汇总。不补零，不借用旧值或健康观测。

## 切换到 Studio

`mcp --demo` 读不到 Studio 发布的产品。Studio 故障模拟仅限沙箱，复制的命令查询已发布产品的当前批次。保持 Studio 运行，在其启动目录使用「接入示例 → 复制验证命令」。用同一绝对 Python 路径加 `-m dpr --home /absolute/path/to/var/console mcp` 启动。源码保留上述环境变量，安装版改用绝对命令路径并去掉 `-m dpr`。仅给子进程从该工作区 `consumer.key` 注入 `DPR_TOKEN`。此宿主消费身份独立于 Studio 成员授权。密钥和管理链接不得进入提示词。结束后关闭试用会话，清除导出的令牌。见[已发布工作区配置](04-M2.md#opencode-接入实测)。

### Codex 追加验收与清理

本机 macOS arm64，新开会话按上面的问题查两个部门，再描述 `traffic.station_daily_volume`，**最后**查询 `pass_date=2026-12-16`、`station_id=S009`，拒绝即停止。实录为一次检索、两次描述、三次查询。最后一次工具返回 `status=FORBIDDEN`、`stage=authorization`，没有 data。模型未报越权数字，也未给出部门合计。此结果仅对应本次本机客户端与模型组合，每次仍要检查原始返回。

退出客户端。仅清理独立试用配置，或移除本次添加的表及工具设置。OpenCode 移除试用服务项。新开会话确认服务已消失。
