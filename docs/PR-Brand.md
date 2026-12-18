# PR 草稿 · 统一 DatumPact 品牌与仓库名称

## 本轮范围

- 项目与仓库名为 `datumpact`，产品品牌为 DatumPact（数契）。GitHub 已在原仓库就地更名并更新简介，新地址为 [kufeng76/datumpact](https://github.com/kufeng76/datumpact)。
- 双语 README、贡献及工程指南、控制台页面标题、项目元数据和仓库链接使用统一名称。明确 DatumPact Spec、DatumPact Runtime 和 DatumPact Studio 的职责。
- 保持 Python 包名与 MCP 服务标识 `datumpact-runtime`、导入名 `dpr`、命令 `python -m dpr`、版本、依赖、协议和目录结构。历史发布标题和运行引擎设计稿保留原名。
- 此草稿只描述品牌调整。工作区已有 M5 和 M6 开发内容，正式提交流程需区分这些差异，详见 [Studio 草稿](PR-Studio.md)。

## 评审与迁移

1. 核对新旧仓库标识以及分支、标签和发布记录。GitHub 仓库更名独立于本地文件变更，远程 README 随后续授权的提交和推送更新。
2. 检查 `tests/test_brand.py` 与原有项目身份测试。四个浏览器脚本仍严格匹配完整页面标题，预期值随产品名更新。实测命令和结果见[验收记录](STATUS.md)。
3. 使用 HTTPS 的其他检出可运行 `git remote set-url origin https://github.com/kufeng76/datumpact.git`。SSH 检出可使用 `git@github.com:kufeng76/datumpact.git`。保留各自协议及非本仓库的远程配置。
4. 移动已有检出时注意虚拟环境和宿主绑定中可能存在绝对路径。先保留可用的旧路径，重新绑定数据源须重新核验。不要直接批量改写历史记录、数据库或密钥。

## 回退影响

回退品牌文案不会回退 GitHub 名称。若需撤销更名，需单独核对旧名称占用情况和权限，并同步检出地址。不要用清空工作区或重置分支的方式撤销更名。
