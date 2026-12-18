# PR 草稿 · DatumPact 工程模块化

## 评审范围

延续前一阶段的仓库更名，在一个 Python 工程内分离契约、连接器、Runtime、制作、助手、Studio、协议与 CLI。保留原有浏览器资源和命令。工作区仍含此前的 Studio 与品牌改动，评审时请结合[品牌草稿](PR-Brand.md)和[工作台草稿](PR-Studio.md)区分范围。

## 建议审阅顺序

1. 对照[工程架构](09-Architecture.md)与[决策记录](decisions/0002-modules.md)，核对模块导入方向及旧路径兼容。
2. 核对 [Host](../src/dpr/runtime/host.py) 和[执行器](../src/dpr/runtime/executor.py)共用的[连接器入口](../src/dpr/connectors/__init__.py)。重点检查授权早于取连接、清单与质量 SQL 同一快照、超时清理和失败时不返回数据。
3. 核对契约文件定位、浏览器静态资源、工作区重启和助手隔离。运行[模块回归](../tests/test_modules.py)与[累计验收](STATUS.md)。

## 兼容与回退

未变更 DPS、接口字段、依赖、数据库表结构和部署命令。旧 Python 导入继续可用。若需回退本次代码，按模块整体还原实现、兼容导出和入口，保留更名前后的产品数据与未提交工作。开发机旧目录链接的清理由本地单独完成，不向运行时加入自动重写绑定或修改审批记录的能力。
