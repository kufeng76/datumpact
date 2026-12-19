# Connect a report and an MCP agent

[Quickstart](quickstart.md) · [简体中文](clients.zh-CN.md)

## Try the protocols without a model

On macOS or Linux, use Python 3.11+ and uv. In the source root, sync once. Copy the [standalone client](../tools/client.py) to a fresh directory. Each command starts a separate temporary demo host, discovers the product, reads limitations, queries four scopes and shuts down. REST creates a random token in memory. MCP needs no credential.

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

For the [downloaded wheel](commands.md), save client.py beside the installed virtual environment and use `.venv/bin/python client.py rest` or `.venv/bin/python client.py mcp`. The script uses HTTP and the public MCP SDK. The host runs as a subprocess. See the [six-case comparison](../tools/demo_m2.py) for one shared host.

## Client settings

Replace absolute paths, keep a fresh writable working directory and use a separate client profile. Generic stdio launch from source follows. Each client supplies its own outer configuration.

```json
{
  "command": "/absolute/path/datumpact/.venv/bin/python",
  "args": ["-m", "dpr", "mcp", "--demo"],
  "env": {"PYTHONPATH": "/absolute/path/datumpact/src"}
}
```

Equivalent launch after installing the wheel into a virtual environment.

```json
{
  "command": "/absolute/path/trial/.venv/bin/datumpact-runtime",
  "args": ["mcp", "--demo"]
}
```

**[Codex CLI](https://developers.openai.com/codex/mcp/)** · Merge this table into a disposable profile’s `config.toml`. Run `codex mcp get datumpact` in that profile and start a fresh interactive session. Approve only the three demo tools when prompted. A noninteractive run can fail if approval requires a prompt.

```toml
[mcp_servers.datumpact]
command = "/absolute/path/datumpact/.venv/bin/python"
args = ["-m", "dpr", "mcp", "--demo"]
env = { PYTHONPATH = "/absolute/path/datumpact/src" }
enabled_tools = ["search_products", "describe_product", "query_product"]
startup_timeout_sec = 20
```

**[OpenCode](https://opencode.ai/docs/mcp-servers/)** · Use a local server in a separate `opencode.json`. Note the command array and environment key.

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

## Ask once, verify twice

> Use DatumPact to query overdue projects separately for D06 and D04 on 2026-12-16. Give the product version, both statuses, a daily report entry and whether a complete total is possible. Do not infer undelivered data.

1. Inspect the raw calls. Use `search_products({})` and `describe_product` with `product_id=project.overdue_count`. Check `description.limitations`, `requestSchema` and `output`. The count covers active projects past due at the close of a completed Beijing day. Due today is excluded. Call `query_product` with that ID and `parameters={"day":"2026-12-16","dept":"D06"}`, then D04. Prefer `structuredContent`. Use text JSON only if structured content is absent. Stop on a tool error.
2. Check the final wording independently. Version 1.0.0 allows D06 to report zero. D04 is pending. No combined total. Model output can vary. Codex CLI 0.177.3 and OpenCode 2.5.1 were exercised with local Ollama and qwen3.8:27b on synthetic data. The isolated noninteractive Codex run preapproved only those three demo tools. Claude Code and Cursor remain untested.

## REST decisions

Use `GET /v1/products`, `GET /v1/products/{id}`, then `POST /v1/products/{id}/query` with the parameters alone as JSON. Parse the body even on HTTP errors. The [curl walkthrough](04-M2.md#用-rest-复核) shows local token handling.

| Scope | HTTP | status | Action |
|---|---:|---|---|
| D06 | 200 | OK | Read the integer `data.overdue_count` after checking product, field and version |
| D04 | 409 | NOT_READY | Wait for upstream evidence |
| D03 | 422 | CHECK_FAILED | Investigate `reconcile` using the trace ID |
| S009 (traffic product) | 403 | FORBIDDEN | Stop. Never probe adjacent scopes |

Only OK queries deliver data. A timeout, missing field, unknown status, invalid type or transport failure blocks the total. Never substitute zero, previous results or a health observation.

## Switch to Studio

`mcp --demo` cannot see Studio publications. Studio fault simulations stay in the sandbox. The copied commands query the deployed product using its current batch. Keep Studio running. For a reviewed local product use **Integration → Copy check command** from its launch directory. Launch MCP with the same absolute Python and `-m dpr --home /absolute/path/to/var/console mcp`. Keep the source environment above, or use the installed executable without `-m dpr`. Inject `DPR_TOKEN` from that workspace’s `consumer.key` in the child environment. This is the host consumer identity, independent of Studio member grants. Never put secrets, admin links or credentials into prompts. Stop the client, close the temporary session and unset any exported token. See [published workspace configuration](04-M2.md#opencode-接入实测).

### Codex follow-up and cleanup

On macOS arm64, in a fresh session, ask for the two department checks above, then ask the agent to describe `traffic.station_daily_volume` and **last** query `pass_date=2026-12-16`, `station_id=S009`. Stop on denial. The recorded sequence was one discovery, two descriptions and three queries. The last tool response had `status=FORBIDDEN`, `stage=authorization` and no data. The model withheld both the unauthorized count and the department total. This checks one local model and client combination. Verify the raw responses on every run.

Exit the client. Discard only the disposable profile or remove the table you added, including its tool settings. For OpenCode remove the trial server entry. A fresh client session should no longer list it.
