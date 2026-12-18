# PR 草稿 · 从 SQL 或自然语言创建可复核的本机数据产品

## 目的与范围

交付 M5.1、M6.1、M5.2、M5.3、M6.2、M6.3 与 M6.4。发布后支持监控查询与跟进质量异常。数据工程师可在没有模型和数据库连接时创建五文件 DPS 草案、跨会话编辑、核对样本和清单，再显式审核。可选本机模型只建议字段及条件。保留管理员原有流程，支持独立开发提审、审核、平台运维与限定范围消费。

## 评审顺序

1. `builder.py` 与 `test_authoring.py`。复用 SQL 和 DPS 编译，确认结构校验不授予发布能力。
2. `drafts.py`、`workspace.py`、`console.py`、`web/` 与 `test_studio.py`。检查独立工作区、修订冲突、私有字段和导出边界。
3. `assistant.py`、`test_assistant.py` 和浏览器脚本。检查请求最小化、失败拒绝、采用前后与发布前置条件。
4. `scenarios.py`、`test_scenarios.py`、`web/review.js`。核对九项隔离测试、独立业务预期、脱敏报告和修复后的重新确认。
5. `reviews.py`、`workspace.py`、`artifacts.py`、`test_version_review.py` 和 `tools/browser_review.py`。检查版本归属、摘要、基准选择、退回与批准的并发失效、发布异常回退和不兼容变更。
6. `monitor.py`、`web/monitor.js`、`test_monitor.py` 和 `tools/browser_monitor.py`。检查时间边界、跨版本隔离、授权与被动健康观测、异常确认的幂等性以及从已有事件库升级。
7. `team.py`、`service.py`、`web/team.js`、`test_team.py` 和 `tools/browser_team.py`。检查服务端操作许可、个人草稿、跨会话提审、授权变化和撤销。说明见[多角色指南](08-Team.md)。

## 证据与风险

详见 [验收命令和实测结果](STATUS.md) 及 [试用步骤](07-Studio.md)。本地三版 Python 各 136 项通过，真实 Chromium、可选本机 Ollama、MySQL 和 Doris 使用合成数据。原始参考程序与断言保留，无新增依赖。开发与本地验证由 Codex 执行，尚未经独立人工评审。未接入真实业务数据，无生产就绪结论。

## 回退

取消 DPR_OLLAMA_MODEL 并重启即可停用模型。若需回退整个工作台，先停止控制台并保留完整工作区，在独立工作区运行原版本。原版本不读取 drafts.sqlite、catalog.sqlite 中的 studio_reviews 表及 events.sqlite 中的 monitor_ack 表。原追踪和观测的列保持不变。旧版本不识别成员和草稿归属，不能让旧版本直接接管多人工作区。已激活的接口不兼容版本需单独评审迁移路径。不得为回退删除用户草稿、数据库或密钥。
