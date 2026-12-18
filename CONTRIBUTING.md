# Contributing to DatumPact · 贡献指南

English and Chinese issues, reviews and documentation are welcome. Choose one change that another developer can reproduce. No Codex, GitHub account or cloud service is needed for local development.

## 1. Find a task

[Choose a first task / 挑选第一项任务](docs/first-contributions.md) · [Report a trial obstacle / 反馈试用卡点](https://github.com/kufeng76/datumpact/issues/new/choose)

Comment on an open issue with your proposed approach. Check for an existing assignee and wait for confirmation to avoid duplicate work. The [milestone index](docs/issues.md) is historical. For a small fix, explain the observed problem and intended behavior in the PR. Discuss protocol, policy, licensing and incompatible DPS changes first. Use the [decision template](docs/decisions/template.md) for material changes. Suspected vulnerabilities go through [private reporting](SECURITY.md).

## 2. Reproduce the change

```sh
uv sync --locked
uv run --locked python tools/ci.py --m2
```

A local checkout is sufficient. When working in Git, create a short-lived topic branch from the current main branch, such as `feat/rest-client-guide`. Start with a failing test, implement the smallest useful change and show the result. Prefer standard-library `unittest` under `tests/test_*.py`. Put implementation in the [owning package](docs/09-Architecture.md) under `src/dpr/`. Import from that package directly. Keep legacy re-exports at the top level for callers. Run `PYTHONPATH=src uv run --locked python -m unittest tests.test_modules` to check the dependency boundaries. Use `uv lock` only when dependencies change and review the diff. Keep the fallback requirements aligned.

- `tools/check.py` is the trusted reference. Do not import it in the runtime. Never use expected counts to synthesize results.
- `tools/ci.py` runs reference checks and test discovery. It adds strict checks when the acceptance adapter is present. `tools/ci.py --m1` always requires the real engine and the CLI. Missing implementation is a failure in strict mode. Use `--m2` to also run the two-domain HTTP and MCP walkthrough.
- Add synthetic tests for both success and rejection. Ensure failures carry no `data` and no sensitive details. Exercise the independent third variant when changing rules.
- Update the relevant docs, both quick starts if commands change, and `CHANGELOG.md` for user-visible changes. Keep outputs and CI logs free of secrets and real data.

## 3. Review and merge

Use a focused PR with a title such as `feat(loader): validate local contract references`. Link its task, describe why, show reproduction commands and results, note API or data exposure changes, and explain rollback. Separate unrelated changes. Do not mix baseline changes into engine fixes. Explain any legitimate baseline correction with before/after evidence and maintainer review.

Human contributors remain responsible for reviewing, testing, and having the right to submit all changes, including AI-assisted patches. Indicate material AI assistance in the PR. Do not send customer artifacts or private code to public services. Submit only material you may contribute under [Apache-2.0](LICENSE). Preserve upstream notices. See [governance](GOVERNANCE.md).

## 中文速览

从[本期任务](docs/first-contributions.md)挑选未分配的开放 Issue，留言说明做法，等维护者确认后开始。先写能复现问题的测试，再补实现。仅提交合成数据。每次 PR 说明动机、影响、验证命令、异常行为和回滚办法。对公共协议、权限和契约的改动提供设计记录。作者负责 AI 辅助代码的审查与验证。不要把企业专属 SQL、账号、内部文档、网络地址或生产输出放进公开仓库。
