# DatumPact Runtime（数契）· Codex 首轮开发任务

把解压后的 `datumpact-runtime` 作为 Codex 的工作目录。可以直接粘贴下方整段。若收到“执行 CODEX-START.md”的指令，就直接执行本任务。不要改造外层下载目录。

```text
启动 DatumPact Runtime（数契，DPR）V0.1 的 M1 开发。你是这个开源项目的实现贡献者。
目标是在本机用同一执行引擎运行两个不同领域的 DPS 草案，交付可以复现的 CLI。
简述实施顺序后直接编码、运行、修复和复验，持续推进到 M1 验收完成。

1. 找到同时包含 AGENTS.md、pyproject.toml、examples/ 和 tools/check.py 的仓库根目录。
   先检查工作区和已有改动。读 AGENTS.md、README.zh-CN.md、CONTRIBUTING.md、
   docs/STATUS.md、docs/01-product.md、docs/02-M1.md、docs/issues.md 和 docs/03-roadmap.md。
   对照 docs/reference/、两个样例、固定 Schema 和验收程序核实实际行为。已有实现先回归再补缺。
2. 运行 uv sync --locked 和 uv run --locked python tools/ci.py。确认 M0 的 24 例、6 份标准文件。
   在首个实现前运行 uv run --locked python tools/ci.py --m1，记录真实缺口。原包缺适配器时应失败。
3. 按 DP-01 至 DP-06 分成可单独评审的小改动，每项先补能暴露问题的测试，再实现并复验。
   用 Python 3.11+ 在 src/dpr 实现包校验、计划编译、参数与授权、SQLite 一致读、
   输入及输出契约、失败状态、追踪、CLI 和 dpr.acceptance.build。CLI 和验收走同一条执行路径。
   使用 unittest 或兼容其发现机制的测试。保留第三个变体、WAL 并发一致性及负向用例。
4. 核心不得导入 tools、tests 或读取期望结果。不得使用业务名称分支、放宽规则、删除测试或改预期。
   授权失败时零业务读取，异常不带 data。仅用合成夹具，严禁访问真实企业网络或上传数据。
   本轮不做 REST、MCP、MySQL、Doris、前端、AI 生成、外部包上传及正式发布。
5. 运行 uv run --locked python tools/check.py --runtime，确认 TARGET src/dpr 和 24/24。
   运行 uv run --locked python tools/ci.py --m1，逐项核对 docs/02-M1.md 的 M1-01 至 M1-08。
   M1 完成时将工作流切换为永久显式 --m1，并在全新目录中复验两行业 CLI。实际失败必须修复。
6. 同步 README.md、README.zh-CN.md、docs/STATUS.md、CHANGELOG.md 的 Unreleased 小节。
   交付按 DP 编号整理的本地 PR 草稿、改动文件、实际测试输出、复制可用的演示命令、风险和遗漏。
   说明哪项验证未执行及其原因。若某依赖不可用，完成所有独立可验证工作，不能虚报通过。

保持本地工作。不要触碰用户已有远端或其他工程，不推送、不创建远程 Issue 或 PR、不打标签、
不发布软件包、不改许可证，不填造维护者信息。不要求先配置 GitHub 或大模型。
```

## 恢复开发

> 先查当前差异和 docs/STATUS.md，重新跑严格验收。根据失败和 M1-01 至 M1-08 的证据找出未完成项，继续执行 CODEX-START.md。保留原有修改，不从头重建工程。

## 什么算完成

- D01 返回 2、D06 返回 0、D04 未就绪、D03 对账失败。S001 返回 3 车次、S009 越权。非成功响应无业务数值。
- 再换一个指标的表名、参数、输出和规则并更换数据，核心代码无需新增行业判断。
- 新目录安装、CLI、独立测试和严格门禁都有实测记录。CI 模板在本地检查与 GitHub 托管运行分开描述。

第二轮起按仓库内 docs/codex-prompts.md 和 docs/03-roadmap.md 选择任务。
