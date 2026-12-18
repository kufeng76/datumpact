# PR 草稿 · 让首次 SQL 制作和 MCP 接入少走弯路

本次延续[战略与隔离演示入口](PR-Strategy.md)，只调整首次使用路径。计时和复现步骤见[交付记录](STATUS.md#首次使用路径复测)。

- [Studio](../src/dpr/web/studio.js) 与[向导](../src/dpr/web/app.js)复用草案生成逻辑。只填 SQL 和 DDL 时直接解析也能得到标识、口径与唯一键建议，已填字段保留。仍须确认业务定义、独立清单和审核决定。
- [MCP](../src/dpr/api/mcp_server.py) 说明检索按字面子串匹配，提醒 Agent 避免立即重试未就绪查询。文本 JSON 直接显示中文，结构化字段与业务决策不变。未新增工具、权限、模型依赖或配置写入。
- [浏览器回归](../tools/browser_studio.py)与[协议回归](../tests/test_demo_clients.py)覆盖新路径。双语 README 指向 [OpenCode 配置](04-M2.md#opencode-接入实测)和[入库单演练](07-Studio.md#从-sql-开始)。

回退只需撤回本轮界面与 MCP 描述、文本编码、对应测试和文档差异。没有数据迁移，保留之前的工作区改动。OpenCode 与本机模型只在独立体验验证中使用，不加入默认 CI。此文件为本地草稿。
