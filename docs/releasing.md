# 维护者手册 · 开源准备与发布

## 首次公开前

- [ ] 确认项目名称、托管组织、代码和文档的权利归属、雇主或客户边界。当前本地草案预填 Apache-2.0。由有权发布者确认后再公开，若调整则同步根许可、元数据、README 与贡献指南，保留上游文件许可。
- [ ] 检查两个上游版本的 LICENSE、NOTICE、来源和摘要。核实新引入的依赖及制品是否需要随附额外声明。检查项目名、仓库名、包名和命令名可用性，不把命名方案当作注册结果。
- [ ] 从干净目录审阅拟提交清单及历史，排除内部代码、客户样本、书籍、密钥、私有镜像 URL、本地配置、数据库和缓存。仅保留合成数据。确认可以公开两份设计稿。
- [ ] 按授权确定维护者，设置可用的私密漏洞报告与行为投诉渠道并实测，更新 SECURITY.md 和行为准则中的联络方式。准备阶段可以一直本地开发。
- [ ] 如果使用 GitHub，建议先在私有环境验证 Actions，再启用受保护的默认分支与必需检查。PR 只使用托管隔离环境和只读权限。审查第三方动作版本。确认外部发布授权之前不创建远端、不推送。
- [ ] 明确标示当前阶段。M0 可作为开发起点，M1 通过后再考虑本地 CLI 预览。不要在说明中承诺已实现的生产服务或已发布的包。

## 版本与发布

区分运行引擎版本、DPS 规范版本、业务产品版本和契约版本。当前本机预览为 `v0.2.0a1`，DPS 仍为 `dps/v0.1`。在形成兼容承诺前，每次破坏性更改都记录受影响的产品、迁移步骤与回滚方式。

1. 从干净副本运行 `uv sync --locked`、`uv run --locked python tools/ci.py --m1`，按 M1-01 至 M1-08 检查证据。M2 还须执行 `uv run --locked python tools/ci.py --m2`。M3 安装 Chromium 后用 `uv run --offline --locked python tools/ci.py --m3` 复验完整浏览器操作，见 [M3 指南](05-M3.md)。M4 在本机 Docker 中运行 `uv run --offline --locked --extra lab python tools/ci.py --m4`，并在候选归档中复验，见 [M4 指南](06-M4.md)。审阅实际托管 CI 和目标平台记录。
2. 为准备发布的版本单开 PR。同步版本、锁文件和 CHANGELOG。生成变更摘要、已知限制、升级与退回步骤。核实默认分支与授权人。
3. 在包含完整源码、许可和上游声明的候选归档中再次验收，生成 SHA-256 并记录对应提交。从指定提交导出完整源码，解包后构建 wheel，再分别验证。不得暗示 PyPI、容器或签名已可用。
4. 获得单独授权后才可创建标签和发布制品。失败时停止分发、记录受影响版本、给出上一可用版本和修复版本。已公开版本保留历史，不覆盖原标签。

## 制品验收与切换

从干净、已审核的目标提交导出完整源码，保留 git 提交号。使用默认跟踪文件清单，不把本地工作区打入归档。以下示例在新的临时目录构建。

```sh
(
set -e
out="$(mktemp -d)"
git rev-parse HEAD
git archive --format=tar.gz --prefix=datumpact-runtime-0.2.0a1/ HEAD > "$out/datumpact-runtime-0.2.0a1.tar.gz"
tar -xzf "$out/datumpact-runtime-0.2.0a1.tar.gz" -C "$out"
cd "$out/datumpact-runtime-0.2.0a1"
uv sync --locked
uv build --wheel
uv run --locked python tools/check_distribution.py
cp dist/*.whl "$out/"
cd "$out"
shasum -a 256 *.tar.gz *.whl > SHA256SUMS
shasum -a 256 -c SHA256SUMS
printf "Artifacts in %s\n" "$out"
)
```

复核元数据、固定 Schema 的摘要、许可、来源、Studio 静态文件和合成夹具清单。解包目录按上文运行 M1 至 M4 及 `tools/tour/` 的 compare、lifecycle、check、check_player 和 check_assess。记录真实数据库版本、限制和实际结果。只有合并目标提交的托管检查和本地验收均通过，才发布该提交。GitHub 预发布说明列出适用范围、备份、恢复、SHA-256 和安装方式。公开后在空目录匿名下载，再按摘要检查并跑安装包，复验后才更新首页直链。

**升级和回退**　停止所有相关进程，完整备份原工作区及权限，不向外发送备份。优先用新目录试用。必须迁移时只打开备份的工作副本。回退时使用上一版本和未迁移的原目录，不混用数据库与密钥。若分发中断，保留历史标签，说明受影响版本，恢复上一可用入口。

## 后续维护

按需确认依赖升级，复核锁文件和上游公告。将真实试点问题最小化为合成回归案例。评估产品包复用时同时记录新增核心代码量、数据源要求、首次成功查询用时和异常解释能力。

## PyPI 发行前检查（尚未上传）

- [ ] 核对 [datumpact-runtime](https://pypi.org/project/datumpact-runtime/) 及连字符、点和下划线归一化后的名称、现有所有者和发布权限。2026-12-20 公开 JSON 查询为 404，不代表预留或可注册。名称冲突时暂停，继续使用现有 GitHub wheel。
- [ ] 另定新版本并复查发布权、许可、锁文件、包内清单和 [wheel 展示文案](runtime.md) 的绝对链接。从审核提交导出到临时目录。用 `uv build --out-dir "$out"` 构建源码包和 wheel，检查解包无私有材料、可从源码包重新构建，记录摘要与提交。
- [ ] 在干净 Git 检出目录可用 `uv run --locked python tools/check_distribution.py "$wheel" "$sdist"` 将源码包逐项对照跟踪文件清单，再验收安装包。在无 Git 元数据的归档中只选本次唯一 wheel 运行 `uv run --locked python tools/check_distribution.py "$wheel"`。另建虚拟环境安装，在仓库外运行双入口、控制台和 [独立客户端](clients.zh-CN.md)，复验矩阵与升级回退。检查项目描述、依赖、许可展示和发行说明。
- [ ] 经独立授权才可配置发布身份或上传。发布后从新目录重新下载并核验摘要、版本与体验。异常时停发并公告受影响范围，获授权后撤回该版本的推荐入口或标为 yanked。恢复上一可用 wheel 链接与原工作区备份，修复版使用新版本号。
