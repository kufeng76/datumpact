# First contributions · 第一次贡献

[Community tasks](https://github.com/kufeng76/datumpact/issues?q=is%3Aissue%20is%3Aopen%20label%3Acommunity) · [Good first issues](https://github.com/kufeng76/datumpact/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22) · [Help wanted](https://github.com/kufeng76/datumpact/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22help%20wanted%22) · [PR guide / 贡献指南](../CONTRIBUTING.md)

**Start with one open issue.** Check its assignee, latest comments and linked PRs. For small docs, tests, a clearly reproduced bug or an agreed standalone example, comment and start immediately. No reply needed, even if an old generic footer says to wait. Coordinate with anyone already working on it. Respect specific holds. Discuss protocols, permissions, security, dependencies and core design first. [Report vulnerabilities privately](../SECURITY.md).

**先查认领状态。** 小型文档、测试、明确缺陷或范围已定的独立示例，留言即可开始，旧模板通用等待语不再适用。已有认领请先协调，具体暂停要求仍有效。协议、权限、安全、依赖和核心架构变更先讨论。欢迎用 AI 助手，提交前请亲自复核、测试并披露协助。

> I’d like to work on this. I’ll check the documented steps in a temporary workspace and share the result.

## Run a first check · 先跑一个检查

From the source root on macOS or Linux with Python 3.11+ and uv, sync once and run a focused test. Swap the module for the one in your issue. No model or external database required.

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_cli
```

## Where to help · 从哪里入手

GitHub tracks availability. Pick one issue and try its first check before editing. Estimates assume a synced environment. For a small test-only change, start with #17.

| Good first issue | Remaining work / 剩余工作 | First check after sync |
|---|---|---|
| [#17 · REST tests](https://github.com/kufeng76/datumpact/issues/17) · 15–30 min | Cover duplicate and unknown filters. 只补边界测试 | `uv run --locked python -m unittest tests.test_transports.Rest` |
| [#18 · English Studio](https://github.com/kufeng76/datumpact/issues/18) · 20–40 min | Match the English orders guide to the UI. 对齐按钮名称 | `uv run --locked python -m unittest tests.test_experience.Discovery tests.test_orders_trial` |
| [#16 · CLI](https://github.com/kufeng76/datumpact/issues/16) · 35–60 min | Reject invalid ports before setup. 避免误建工作区 | `uv run --locked python -m unittest tests.test_cli` |
| [#3 · REST docs](https://github.com/kufeng76/datumpact/issues/3) · 35–60 min | Cover two missing curl cases and link the [existing table](clients.md#rest-decisions). 补命令，复用已有表格 | `uv run --locked python -m unittest tests.test_demo_clients tests.test_transports` |
| [#4 · Python](https://github.com/kufeng76/datumpact/issues/4) · 30–60 min | Show how a missing station changes a total. 两站离线示例 | `uv run --locked python -m unittest tests.test_external` |

Another docs option is [#5 · Busy ports](https://github.com/kufeng76/datumpact/issues/5). Reproduce a conflict in two disposable workspaces and verify recovery. 双终端排错，勿终止其他进程。

### Help wanted · 寻求协助

- [#19 · REST and MCP discovery](https://github.com/kufeng76/datumpact/issues/19) — Discuss visibility before extending product search to tags. 先讨论授权与标签可见性。
- [#7 · Accessibility](https://github.com/kufeng76/datumpact/issues/7) — Test keyboard navigation and focus in Chrome with H.264 playback. 先补键盘验收，发现具体问题后再讨论修复。
- [#8 · Python REST](https://github.com/kufeng76/datumpact/issues/8) — Connect to an already running host. [The current client](../tools/client.py) starts its own. 先协调独立进程的范围和退出码。
- [#9 · TypeScript](https://github.com/kufeng76/datumpact/issues/9) — Validate REST responses in an isolated Node example. 先讨论示例依赖，不改 Python 安装流程。

### More community tasks · 其他社区任务

- [#6 · SQL migration](https://github.com/kufeng76/datumpact/issues/6) — Explain two rejected orders queries in both languages. 保留现有拒绝行为，需在 Studio 复验。
- [#10 · Stocktake](https://github.com/kufeng76/datumpact/issues/10) — Build an independent package and tests using the current contract. 使用既有授权映射和独立清单。

AI coding assistants are welcome. Review, test and disclose material assistance yourself.

The [English trial card](10-First-Trial.en.md) and [second MCP walkthrough](clients.md#codex-follow-up-and-cleanup) already exist. Skip duplicate translations or client setups for #2 and #11.

只在临时工作区使用合成数据。提交命令、观察结果和未测项，勿附令牌、真实数据或私人路径。[局部验证与完整 CI](../CONTRIBUTING.md#broader-verification) · [维护者任务规则](community/maintenance.md)
