# First contributions · 第一次贡献

[Open tasks / 公开任务](https://github.com/kufeng76/datumpact/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22help%20wanted%22) · [Beginner tasks / 入门任务](https://github.com/kufeng76/datumpact/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22) · [Pull request guide / 贡献指南](../CONTRIBUTING.md)

Find an open, unassigned issue and leave a comment with your approach. Wait for a maintainer to confirm before starting. The list below describes the first batch. GitHub tracks availability. A title without an open issue is not available to claim.

在未分配的开放 Issue 下留言说明打算怎么做，等维护者确认后开始。下方是首批题目和验收范围，认领状态以 GitHub 为准。请用合成数据，安全问题走[私密报告](../SECURITY.md)。

From the repository root run `uv sync --locked`. Use a new temporary workspace. Keep credentials, internal paths, private SQL and business records out of reports. For browser tests install Chromium per [the guide](commands.md). Run the check listed for your task and include evidence of the new behavior. See [contribution rules](../CONTRIBUTING.md) for the full regression run.

先在源码根目录执行 `uv sync --locked`。只用新的临时工作区，按题目运行检查并提供新增行为的验证证据。所有日期示例使用 `2026-12-16`。

The [English card](10-First-Trial.en.md) and [client trial](clients.md) now overlap parts of #2, #3, #8 and #11. Check current scope with maintainers before duplicating work.

[英文任务卡](10-First-Trial.en.md)和[客户端演练](clients.zh-CN.md)已覆盖 #2、#3、#8、#11 的部分范围。认领前请核对剩余工作。

## Good first issue · 入门

### [English first-trial card / 英文首次试用任务卡](https://github.com/kufeng76/datumpact/issues/2)

Translate `docs/10-First-Trial.md` into `docs/10-First-Trial.en.md`. Link both directions. Keep the ten-minute clock, separate MCP and REST routes, S002 and S005, and the empty response table. Do not reveal answers or translate the observer sheet into the participant card.

只翻译参与者任务卡。核对两种路线，保留独立计时、超时记录和停止服务步骤，不提前泄露答案。

**Check / 验收**　`uv run --locked python -m unittest tests.test_demo_clients`. Follow the translated REST path once, including teardown. Verify the page contains neither a filled answer nor a secret.

### [REST client decision table / REST 状态处理速查](https://github.com/kufeng76/datumpact/issues/3)

Extend `docs/commands.md` and `docs/commands.zh-CN.md` with one short table and runnable loopback requests. Start from `docs/04-M2.md`. Show D06 (200), D04 (409), D03 (422) and S009 (403). Distinguish HTTP status from business status, and never print the bearer token.

补全现有 200、409 示例缺少的拒绝和对账失败路径。逐项说明客户端能否读数和下一步动作。保持服务接口不变。

**Check / 验收**　`uv run --locked python -m unittest tests.test_demo_clients tests.test_transports`. Reproduce all four rows using `serve --demo`. Only the 200 row has `data`.

### [Never sum a missing count / 两站合计的错误示例](https://github.com/kufeng76/datumpact/issues/4)

Add a small pure Python example in `examples/report-total/` and tests in `tests/test_report_total.py`. Contrast a misleading default-to-zero sum with a complete total. Use synthetic station responses for S001, S002 and S005. Keep credentials and live calls out of this example.

用两个已确认响应演示合法合计，再用未就绪响应复现误报零值。不要改动执行器，也不要让错误示例成为默认调用路径。

**Check / 验收**　`uv run --locked python -m unittest tests.test_report_total`. Assert S001 + S002 gives 3, two distinct confirmed zero inputs give 0, and S002 + S005 withholds the total in either order. Also exercise a denied response.

### [Recover from a busy port / 端口占用复现与恢复](https://github.com/kufeng76/datumpact/issues/5)

Extend the short port note in `docs/quickstart.md` and `docs/quickstart.zh-CN.md`. Start two local consoles with distinct disposable workspaces and the same port. Explain how to distinguish a busy port from a locked workspace. Never stop an unrelated process.

补一段完整的双终端复现流程。保留第一个实例，第二个改用自动分配端口。不附实际本地路径、管理员密钥或带密钥的链接。

**Check / 验收**　`uv run --locked datumpact-runtime console --no-open --port 0 --workspace var/port-trial` in a clean checkout. Verify both instances answer, stop only the test instances and confirm restart works.

### [Two unsupported SQL rewrites / 两种不支持的 SQL 写法](https://github.com/kufeng76/datumpact/issues/6)

Use `examples/wizard/orders` in both `docs/sql-migration.md` and `docs/sql-migration.zh-CN.md`. Add two examples beyond the existing UPPER case, such as a grouped count and a join that duplicates rows. Show the actual preflight message and the conditions needed for a safe upstream preparation step.

展示分组和一对多联表对口径的影响。对照样本说明哪种情况下无法等价改写，保留拒绝行为，不扩展 SQL 语法。

**Check / 验收**　`uv run --locked python -m unittest tests.test_adoption tests.test_builder`. In Studio verify both unsupported inputs fail and the unchanged supported control still runs.

### [Keyboard playback and focus / 演示播放器键盘验收](https://github.com/kufeng76/datumpact/issues/7)

Extend `tools/tour/check_player.py` to navigate `docs/media/index.html` using Tab, Enter and Space. Check visible focus and current chapter after switching videos. Cover both desktop English and narrow Chinese layouts. Change the player only if the new test exposes a defect.

现有检查以点击为主。请用键盘完成章节切换，确认隐藏控件不会困住焦点，不替换视频文件。

**Check / 验收**　`uv run --locked python tools/tour/check_player.py` with Chrome. Assert time advances in the selected clip, focus remains usable and a single keystroke does not trigger two chapter changes.

## Help wanted · 进阶

### [Standalone Python REST client / 独立 Python REST 客户端](https://github.com/kufeng76/datumpact/issues/8)

Build `examples/clients/python/report.py` and `tests/test_python_report.py`. Use the standard library only, a loopback service and a token from the environment. Discover the product and read its request schema before querying. Keep the client independent of the Runtime import and the MCP SDK.

从仓库外运行，允许指定回环端口，设置超时。不要打印令牌。区分业务异常与网络错误，说明退出码。

**Check / 验收**　`uv run --locked python -m unittest tests.test_python_report`. Against `serve --demo` assert D06 prints a verified zero, D04 and S009 return nonzero exits without a count, and a closed port gives a bounded error.

### [Typed TypeScript REST example / TypeScript 类型安全示例](https://github.com/kufeng76/datumpact/issues/9)

Add an isolated `examples/clients/typescript/` example using fetch and a discriminated result type. Validate external JSON before narrowing. Read a temporary token from the environment, use loopback only and document the tested Node version. Keep Node out of core setup.

成功分支才能读取数字。覆盖无数据的失败响应、畸形 JSON 和超时。测试命令放在示例目录，不改 Python 依赖或默认 CI。

**Check / 验收**　`npm test --prefix examples/clients/typescript` after the documented local setup. Show D06 = 0, D04 pending, S009 forbidden and rejection of an OK response missing its count.

### [Portable stocktake example / 仓储盘点样例](https://github.com/kufeng76/datumpact/issues/10)

Create a standalone synthetic `examples/stocktake/` DPS package plus `tests/test_stocktake.py`. Model daily stocktake discrepancies with a separate manifest, a warehouse scope and the existing authorization mapping. See `tests/portability.py` for the pattern. Keep the built-in demo and reference fixtures unchanged.

独立清单核对全部盘点行，指标只统计差异行。使用独立的合成字段和规则名。不得在内核增加行业分支。

**Check / 验收**　`uv run --locked python -m unittest tests.test_stocktake` and `uv run --locked datumpact-runtime validate examples/stocktake`. Cover positive, confirmed zero, missing manifest, short delivery and denied scope. All non-OK responses omit `data`.

### [A second MCP client walkthrough / 第二种 MCP 客户端实测](https://github.com/kufeng76/datumpact/issues/11)

Add a versioned walkthrough under `docs/` for a local stdio client other than OpenCode. Link from `docs/04-M2.md`. Use `mcp --demo` with synthetic data, document how to remove the configuration and keep private paths out of screenshots. No cloud requirement or new core dependency.

记录客户端、系统版本与工具调用步骤。展示发现产品、读取限制和参数，再核对 D06、D04 与越权结果。分别说明工具返回与模型回答。

**Check / 验收**　`uv run --locked python -m unittest tests.test_demo_clients` plus the third-party run. Include sanitized results demonstrating zero, pending and denied states. Do not claim compatibility from the automated tests alone.
