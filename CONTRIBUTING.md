# Contributing to DatumPact · 贡献指南

English and Chinese are welcome. You can work locally on macOS or Linux with Python 3.11+ and [uv](https://docs.astral.sh/uv/). The built-in examples need no account, model, container or external database.

## Pick one change

[Choose a first task](docs/first-contributions.md) · [Report a trial obstacle](https://github.com/kufeng76/datumpact/issues/new/choose) · [Private security reports](SECURITY.md)

Check the open issue, recent comments, assignee and linked PRs. If someone is already working on it, offer to help or pick another task.

- **Comment and start immediately** for small docs, tests, isolated examples with agreed scope and clearly reproduced bugs within current behavior. No maintainer reply is needed. This replaces the generic wait instruction in older issue footers. Respect a specific hold or unresolved design question.
- **Discuss first** for public interfaces, protocols, permissions, security, policy, DPS compatibility, dependencies, licensing or core architecture. File an issue before changing a public interface. Agree on scope before coding and use the [decision template](docs/decisions/template.md) for material changes. Report suspected vulnerabilities privately.
- For a small fix without an issue, describe the problem and expected behavior in one focused PR. The [milestone index](docs/issues.md) is historical.

> I’ll take this. I can reproduce it on Python 3.12 and will add a CLI regression test. I’ll post the command and result here.

AI coding assistants are welcome on contributor-led work. Review and test the patch yourself, disclose material assistance in the PR and keep private inputs out of prompts. Maintainer automation leaves [community tasks](docs/community/maintenance.md) to contributors.

## Run one check first

From a source checkout, run the first command once. The second is a small example. Substitute the module from your issue. The first sync may download dependencies.

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_cli
```

Use a short-lived branch from current main. Reproduce a bug with a failing check first. For coverage of working behavior, show what was missing and keep the new test green. For docs, run the steps you change and check the links. Use fresh temporary workspaces and synthetic inputs only.

## Broader verification

| Scope | Command |
|---|---|
| Module boundaries | `uv run --locked python -m unittest tests.test_modules` |
| Reference, all unit tests, real runtime, portability and CLI | `uv run --locked python tools/ci.py --m1` |
| The same checks plus real REST and MCP demos | `uv run --locked python tools/ci.py --m2` |

**Full PR CI** runs on GitHub. The [workflow](.github/workflows/ci.yml) adds the OS and Python matrix, Chromium, replay, English Studio and distribution checks. For local browser work follow [M1–M3 setup](docs/commands.md#try-the-local-console). A focused PR can start with the relevant check. Say what you ran and what remains for CI.

- Use standard-library `unittest` under `tests/test_*.py`. Put runtime changes in the [owning package](docs/09-Architecture.md) under `src/dpr/`, import it directly and preserve legacy exports. Run `uv lock` only for agreed dependency changes and keep fallback requirements aligned.
- Keep `tools/check.py` independent. Never import it into the runtime or synthesize results from expected counts. Preserve the baseline and portability assertions. Document any necessary baseline correction separately with before/after evidence for review.
- Test success and rejection. Only successful queries return `data`. Keep logs and failures free of sensitive details. Run the independent third product when changing rules.
- Update relevant docs and `CHANGELOG.md` for user-visible changes. Keep both READMEs and quickstarts aligned when public commands change.

## Send a focused PR

Use the [PR template](.github/PULL_REQUEST_TEMPLATE.md). Link the issue, explain the effect on users, include commands and observed results, identify compatibility or exposure changes and describe rollback. Submit only material you can contribute under [Apache-2.0](LICENSE). Preserve upstream notices. See [governance](GOVERNANCE.md).

## 中文速览

从[首次贡献索引](docs/first-contributions.md)选开放任务，先查指派、留言和关联 PR。小型文档、测试、范围明确的独立示例和可复现的明确缺陷，**留言即可开始，无需等回复**。旧模板的通用等待语已由本规则取代。有人在做时先协调，具体暂停要求仍有效。公共接口、协议、权限、安全、策略、契约、依赖、许可及核心架构变更先讨论，漏洞走[私密报告](SECURITY.md)。

源码根目录先执行 `uv sync --locked`，再跑题目指定的单个测试模块。完整 CI 另含浏览器、打包和多平台验证。可使用 AI 助手，由作者复核、实测并披露实质性协助。PR 写明复现、影响、命令、结果、未测项和回滚方式。只用合成数据，勿提交密钥、个人路径、业务 SQL 或原始日志。
