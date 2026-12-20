# First trial · Reply to an operations colleague

[简体中文](10-First-Trial.md)

You are preparing a daily traffic report. A colleague wants passage counts at two stations on December 16, 2026. Use DatumPact to find out what belongs in the report.

**Start one 10-minute timer when you open this page.** Setup is complete and your terminal is at the source root. Use only local synthetic data. You may follow the links below. Keep keys and real data out of prompts. Record the first obstacle and stop at ten minutes, even if unfinished.

## Checklist

- [ ] **Minutes 0–2** · Run the demo. Pick any two lines and describe a difference.

```sh
PYTHONPATH=src .venv/bin/python -m dpr demo
```

- [ ] **Minutes 2–8** · Use the one route selected before the trial. Record the product ID, version and parameters.

**A · Third-party agent via MCP**

Run `pwd` for the absolute source path. Use the [stdio settings](clients.md#client-settings) or the OpenCode block on that page in a disposable session. Use a local model and only DatumPact tools. Choose `mcp --demo`. No token or Studio workspace is needed.

> Use DatumPact to check traffic passages for stations S002 and S005 on 2026-12-16. Give the product and version, each query status and what I can write in the daily report.

Inspect the actual tool returns for the description and both queries. Record whether the client lets you see them.

<details>
<summary><strong>B · REST when an agent is unavailable</strong></summary>

Use one terminal. Wait for the printed loopback address and confirm it belongs to this process. If the port is busy, change it in both blocks.

```sh
export DPR_TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe())')"
PYTHONPATH=src .venv/bin/python -m dpr serve --demo --port 8765 &
demo_pid=$!
```

Discover the traffic product, read its description and request fields, then query both stations. Answer the same question as in A.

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

Stop only the server you just started and clear the temporary token.

```sh
kill "$demo_pid"
wait "$demo_pid"
unset DPR_TOKEN
```

</details>

- [ ] **Minutes 8–10** · Write one sentence per station in your own words. Which fields support each sentence? Can you report a combined total now? What does DatumPact add for a colleague who already has a working SQL query? Answer without further help from the agent.

## Return your notes

Stop the clock when done. Close the trial session or server. Feedback is voluntary. Skip any question. Leave out credentials, logs, real SQL, screenshots, customer settings and paths.

| Item | Your notes |
|---|---|
| Route, client and version | |
| Elapsed mm:ss at demo / discovery / both queries / explanation | |
| Product, version and request fields | |
| S002 conclusion and evidence | |
| S005 conclusion and evidence | |
| Total and benefit for your colleague | |
| First obstacle, expectation and observation | |
| Number of hints, what helped, one improvement | |
| Completion and separate installation time | |
| Interest in trying your own SQL and availability of independent batch evidence | |

If time ran out, record the last step reached.
