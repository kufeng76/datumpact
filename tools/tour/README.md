# Reproduce the DatumPact walkthrough

Run from the repository root on a trusted macOS or Linux machine. Use Python 3.11+, uv, Chromium, a Chinese system font and FFmpeg with ffprobe, libx264 and GIF palette filters. These are recording requirements. The [developer quickstart](../../docs/quickstart.md) requires neither FFmpeg nor Playwright.

```sh
uv sync --locked
uv run --locked playwright install chromium --only-shell
uv run --offline --locked python tools/tour/record.py
uv run --offline --locked python tools/tour/render.py
uv run --offline --locked python tools/tour/check.py
```

- **Capture.** Playwright records Chromium in a temporary loopback workspace. It publishes only the bundled station example there and runs [both clients](query.py). The console uses a random port. The command on screen shows the default invocation for viewers. Terminal panels display selected fields from real subprocess output, with no shell history. No administrator credential is typed on camera. Raw video and cue times go under ignored `var/tour`. For a smoke test use `record.py --quick` before the full take. It replaces the working files and is too short to render.
- **Edit.** The cue text and hold times live in [record.py](record.py). [render.py](render.py) uses cues 5–9 for the loop. Update the crop and cue selection if the layout changes. It replaces the MP4, GIF and two SRT files in `docs/media`. The video is silent with bilingual callouts beside the recording. The SRT files are optional text tracks.
- **Review.** Check the first frame, the transitions between zero and unavailable, and the final REST and MCP lines. Check free space around Chinese and English text. Inspect the video for keys, private paths or unrelated content before publishing. Timing and trace IDs vary. Keep the short loop small enough for the README.
- **Still images.** Run `uv run --offline --locked python tools/browser_m3.py --screens var/shots` and review `var/shots/wizard.png` before copying it to `docs/media/wizard.png`. The bilingual SVG files are editable source. Update both languages together.
- **Verification.** The media check validates local links, parses SVGs, checks media dimensions and duration, decodes the videos and GIFs and compares the six CLI decisions. Run the full browser gate with `uv run --offline --locked python tools/ci.py --m3`. Record actual results and outstanding limitations in [STATUS](../../docs/STATUS.md).

## 维护提示

从仓库根目录按上方顺序执行。仅录屏需要 Playwright、Chromium、中文字体、FFmpeg 和 ffprobe。录制使用独立临时工作区与合成模板，终端画面按真实命令输出排版。工作文件在 `var/tour`，正式生成会覆盖 `docs/media` 中的视频、动图和两份字幕。快速冒烟模式会替换工作文件，之后须重新完整录制。

人工复查首帧、字幕、故障与恢复、审核发布和两种客户端结果。检查是否露出凭据或本机隐私。修改镜头顺序后同步调整动图截取区间。更新图示时同步维护两种语言。独立用户计时、第三方 Agent 和生产环境需要分别验证。

## Local agent and streaming

The optional [agent client](agent.py) uses the MCP SDK, a disposable synthetic host and Ollama on loopback. Use an installed local model with tool calling. The published take used `qwen3.8:27b`. The prompt asks for discovery, schema inspection, separate queries and a short Chinese report. No department result is supplied to the model in the prompt. Review the actual final answer after every recording.

```sh
.venv/bin/python tools/tour/agent.py
.venv/bin/python tools/tour/record_agent.py
.venv/bin/python tools/tour/check.py
.venv/bin/python tools/tour/check_player.py
```

The agent recording shows events from a live subprocess in a dedicated browser view. Only the question, selected tool fields and the model answer appear. It adds reading time between calls. The agent clip is silent, with a Chinese answer and an English summary in the player. Model behavior and latency can vary. Update the README quotation if the answer changes.

Open `docs/media/index.html` locally. The playback test needs Chrome with H.264 support. After publishing, run `.venv/bin/python tools/tour/check_player.py --url https://kufeng76.github.io/datumpact/`. Check both sizes and all eight chapter buttons. Keep chapter times synchronized with the exported captions. The Pages branch `codex/demo-site` contains only the player, assessment page, five MP4 files, eight SRT files and `.nojekyll`. Publish those reviewed files to the root of that branch when updating the player. Keep private recordings and workspaces out of Pages.

本地模型仅用于可选的 Agent 实录。录制前确认使用本机推理与合成样例。界面按真实工具事件更新，预留阅读时间。检查模型回答没有把缺失数据计为零，再核对中英文首页。播放器可直接打开，发布后使用上方带 `--url` 的命令复验。静态站点只同步播放器和演示素材。

## Orders, estimates and version reuse

Use the [SQL guide](../../docs/sql-migration.md) and [version exercise](../../docs/version-reuse.md) to check the narrative. Run the following after the developer setup above.

```sh
uv run --locked --no-dev python tools/tour/lifecycle.py
uv run --locked python tools/tour/record_orders.py
uv run --locked python tools/tour/render.py migration
uv run --locked python tools/tour/render.py versions
.venv/bin/python tools/tour/check.py
.venv/bin/python tools/tour/check_player.py
.venv/bin/python tools/tour/check_assess.py
```

The capture uses two disposable hosts. The second preloads 1.0.0 before recording. Results panels format verified fields from fresh HTTP, MCP and console calls. The loop uses three captured panels. Check the first and last frames and both language tracks. A quick run of `record_orders.py --quick` replaces working files with abbreviated takes. Record again at full length before rendering. Check deployed estimates with `.venv/bin/python tools/tour/check_assess.py --url https://kufeng76.github.io/datumpact/assess.html`.

订单演示使用两个独立临时宿主，第二段预先发布 1.0.0。三栏画面汇总真实响应，动图取自三次查询画面。复核录屏、字幕和预期版本后再同步静态文件。评估页仅在浏览器内计算，确认假设示例、负收益、零次变更和无效输入。

## Playback recovery

The hosted player normally streams byte ranges. If playback is still waiting after five seconds, it requests a complete copy of the current MP4 and resumes at the same time. Pausing or changing chapters cancels pending recovery. Local files play directly. The browser check also blocks a simulated range request, verifies playback past 01:06 from a full response, then switches clips.

公网播放器连续等待五秒后会尝试下载当前完整视频，从原位置继续播放。暂停或更换章节会取消待处理的恢复请求。本地文件直接播放。测试额外模拟分段请求卡住，核验恢复时间和后续视频切换。


## Studio team walkthrough · 团队协作实录

```sh
uv run --offline --locked python tools/tour/record_studio.py --screens var/studio
uv run --offline --locked python tools/tour/render.py studio
uv run --offline --locked python tools/tour/check.py
uv run --offline --locked python tools/tour/check_player.py
```

Follow [the walkthrough](../../docs/studio-tour.md). The recording switches between server-issued member sessions on one screen. Key issuance happens off camera. It checks the reader, REST and MCP against the same product. The final panel summarizes those checks. Inspect the recording, both subtitle files and the four `studio-` stills (start, unchecked, repair, diff) before copying those stills to `docs/media`. A `--quick` run overwrites the raw take. Use a full take for rendering.

[实操指南](../../docs/studio-tour.zh-CN.md)使用同一入库单产品。录像通过服务端签发的不同成员身份切换，签发过程不入镜。片尾汇总消费成员和两个协议的实测结果。另用 `tools/browser_m3.py --screens var/shots` 核对 workbench、preview、wizard、preflight-error 四张截图，前两张分别对应 `docs/images/console.png` 和 `docs/images/preview.png`，后两张放入 `docs/media`。

## Rebuild the interactive replay

Run in the source root after `uv sync --locked`. Regeneration uses a new local workspace. Normal scenes compare Studio, HTTP and MCP business fields. Only Studio injects a missing manifest into a separate in-memory D06 fixture. No model is involved.

```sh
.venv/bin/python tools/tour/replay.py
.venv/bin/python -m unittest tests.test_replay
site="$(mktemp -d)/site"
.venv/bin/python tools/tour/replay.py --export "$site"
.venv/bin/python -c 'import sys,uvicorn; from starlette.staticfiles import StaticFiles; uvicorn.run(StaticFiles(directory=sys.argv[1],html=True),host="127.0.0.1",port=8827)' "$site"
```

Open `http://127.0.0.1:8827/playground.html?lang=en`. Switch to Chinese with `?lang=zh`. In a second terminal run the checks below. Chrome with H.264 is needed for the existing player test. Use a server supporting HTTP byte ranges for chapter seeking. Ctrl+C stops preview. Export reruns the synthetic capture and stops before creating the directory if records.js differs. It includes only the public allowlist and an empty .nojekyll.

```sh
.venv/bin/python tools/tour/check_replay.py http://127.0.0.1:8827 var/replay-shots
.venv/bin/python tools/tour/check_player.py --url http://127.0.0.1:8827/index.html
.venv/bin/python tools/tour/check_english.py var/english-shots
```
