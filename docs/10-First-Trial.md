# 数契首次试用 · 给运营同事回一条消息

[English](10-First-Trial.en.md)

你负责准备一份收费站日报。同事想知道两个站在 2026 年 12 月 16 日的通行车次。请用数契查一遍，然后告诉同事，日报里该怎么写。

**从打开本页开始计时，限时 10 分钟。** 试用环境已备好，终端位于源码根目录。只用本机合成数据。可以查阅本页链接，不看验收答案，不把密钥或真实数据发给 Agent。卡住时记下当时的操作，时间到就停，没做完也有价值。

## 任务清单

- [ ] **前 2 分钟，看看数契返回什么。** 运行下面的命令，从六行中任选两行，说说你看到了什么差别。

```sh
PYTHONPATH=src .venv/bin/python -m dpr demo
```

- [ ] **第 2 至 8 分钟，接入一个客户端。** 按事前选定的路线操作，只做一条。记录你发现的产品名、版本和参数。

**A · 第三方 Agent 通过 MCP 接入（优先）**

运行 `pwd` 取得仓库绝对路径。按[通用 stdio 配置](04-M2.md#连接自己的-mcp-客户端)或 [OpenCode 配置](04-M2.md#opencode-接入实测)的第一段 JSON，将 `mcp --demo` 接入独立试用会话。使用本机模型，只开放数契工具。无需令牌，不用切换到 Studio 工作区。向 Agent 提问：

> 请通过数契查询 2026 年 12 月 16 日 S002 和 S005 两个收费站的通行车次。说明使用的产品、版本和各站的查询状态，给出能写进日报的结论。

展开工具调用记录，找到实际的产品说明和两个站点各自的查询返回。若看不到原始返回，请记下这一点。

<details>
<summary><strong>B · REST 接入（没有可用 Agent 时选这条）</strong></summary>

在同一个终端执行。先启动临时服务，等它打印地址，确认是本次启动的服务。如端口已占用，请换用空闲端口并同步修改下方地址。

```sh
export DPR_TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe())')"
PYTHONPATH=src .venv/bin/python -m dpr serve --demo --port 8765 &
demo_pid=$!
```

检索收费站产品，查看产品说明和请求字段，再查两个站。对应的业务问题与 A 相同。

```sh
base=http://127.0.0.1:8765/v1/products
printf 'Authorization: Bearer %s\n' "$DPR_TOKEN" | curl --noproxy '*' -sS -H @- "$base?q=traffic" -w '\n'
product="$base/traffic.station_daily_volume"
printf 'Authorization: Bearer %s\n' "$DPR_TOKEN" | curl --noproxy '*' -sS -H @- "$product" -w '\n'
for station in S002 S005; do
  printf 'Authorization: Bearer %s\n' "$DPR_TOKEN" | curl --noproxy '*' -sS -H @- \
    -H 'Content-Type: application/json' -w ' HTTP %{http_code}\n' \
    -d "{\"pass_date\":\"2026-12-16\",\"station_id\":\"$station\"}" "$product/query"
done
```

结束时在原终端关闭刚启动的服务并清除临时令牌。

```sh
kill "$demo_pid"
wait "$demo_pid"
unset DPR_TOKEN
```

</details>

- [ ] **最后 2 分钟，用自己的话回答。** 分别给两个站写一句日报结论，指出你依据的返回字段。不要再问 Agent。两站合计现在能报给负责人吗？如果同事已经有一条能算车次的 SQL，接入数契还能帮他解决什么问题？

## 交回这张记录

完成回答时停表。只填必要信息，不附原始日志、密钥、截图或完整路径。计时结束后关闭试用会话或临时服务。

| 项目 | 你的记录 |
|---|---|
| 路线、客户端及版本 | |
| 首次看到演示 / 首次查到产品 / 两站查完 / 说完结论（累计分秒） | |
| 产品、版本、请求字段 | |
| S002 的结论与依据 | |
| S005 的结论与依据 | |
| 能否报两站合计？数契对同事有什么价值？ | |
| 最先卡在哪一步？当时预期什么，实际看到了什么？ | |
| 求助次数、得到的提示、最想改的一处 | |

如果时间到了还没有完成，填到最后一步即可。反馈自愿，可跳过任何问题。若愿意，请另记是否完成、安装耗时、是否想试自己的 SQL、上游能否提供独立对账依据。不要提供 SQL 或客户资料。
