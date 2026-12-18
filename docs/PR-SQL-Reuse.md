# PR 草稿 · 评估已有 SQL 接入与版本复用

开发者可以从 [SQL 迁移指南](sql-migration.zh-CN.md) 判断适用范围，按本团队的工时[估算收益](https://kufeng76.github.io/datumpact/assess.html?lang=zh)，再用同一组订单[复验升级与回滚](version-reuse.zh-CN.md)。

- 双语首页和快速指南新增两个入口。发布三组双语图、两段带双语说明的无声录屏、四份字幕和结果动图。静态估算页仅在浏览器内计算。
- 在公网重新克隆，按 README 同步非开发依赖后执行 `uv run --locked --no-dev python tools/tour/lifecycle.py`。同一 MCP 会话、REST 和控制台三次均返回 3、2、3，缺清单和错误行数的独立试跑均无 data。
- [本地验收记录](STATUS.md)包括 93 项测试、浏览器验收和媒体检查。四组 GitHub 回归通过。公网两段录屏中英文直达链接均可播放，八个更新文件与本地一致。连续切换主片章节曾遇到分段加载卡住，已补充等待五秒后从完整文件恢复的逻辑。最终公网复验覆盖七个章节、字幕与估算页。额外用拦截分段请求的测试验证从 66 秒恢复并切到下一段。手机宽度验证使用桌面 Chrome。
- 工时为假设，试跑使用本机合成样例与模拟审核。没有采集真实客户数据、独立新手耗时或生产收益。运行内核与产品版本未变。
- 需要回退时分别撤销主分支和演示站点的后续修复及对应初始提交，无需迁移数据库。本文件仅供本地评审。

[主分支](https://github.com/kufeng76/datumpact/commit/03d723d65b3462427e2cfd6fc22cb5e9bae2941d) · [站点](https://github.com/kufeng76/datumpact/commit/dbb3fc6e760947b990fbf0d86dfa0f0ba5123f97) · [四组回归](https://github.com/kufeng76/datumpact/actions/runs/50217341414) · [Pages 部署](https://github.com/kufeng76/datumpact/actions/runs/50217331726)

[播放器修复](https://github.com/kufeng76/datumpact/commit/c4873baae25ccccefb98873f521cccdc8ad50852) · [站点更新](https://github.com/kufeng76/datumpact/commit/60015c780b297f6164956d03545c0ac31cd897d1) · [修复后回归](https://github.com/kufeng76/datumpact/actions/runs/50218100996) · [修复后部署](https://github.com/kufeng76/datumpact/actions/runs/50218095036)
