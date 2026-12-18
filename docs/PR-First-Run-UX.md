# PR 草稿 · 修复首次接入并公开 SQL 对照与 Agent 实录

开发者可以直接比较普通 COUNT 和批次核验结果，观察同一 SQL 产品通过两种协议被调用，以及 Agent 面对数据暂缺时的回答。首页和快速指南已同步更新。

- P0 修复剪贴板命令中的换行，按实际复制内容验证。客户端分开检查跨协议一致性和可选预期值。
- P1 增加交互式 CLI 摘要、五个部门的隔离 SQL 实验、章节播放器和本机 Ollama 通过 MCP 查询合成样例的独立录屏。
- 验收范围见 [STATUS](STATUS.md)。新手路径复验使用独立源码目录、空依赖缓存和新工作区。合成数据与真实协议均已核对。尚无独立开发者的计时数据。
- 部署的演示页从独立分支提供静态文件。更新时同步播放器与录屏，使用 [维护说明](../tools/tour/README.md) 复测。无需数据库迁移，运行内核不依赖模型。
- 若回退，撤销主分支对应提交并单独处理静态站点。终端脚本可显式选择 JSON。此文件为本地评审记录。

[公开提交](https://github.com/kufeng76/datumpact/commit/e4d2ec2f0ec97e6750b7b10564ced18a7c2ce803) · [四组托管回归](https://github.com/kufeng76/datumpact/actions/runs/50210968026) · [Pages 发布](https://github.com/kufeng76/datumpact/actions/runs/50210777515)
