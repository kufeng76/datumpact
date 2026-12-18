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
- **Still images.** Run `uv run --offline --locked python tools/browser_m3.py --screens var/shots` and review `var/shots/wizard.png` before copying it to `docs/media/wizard.png`. The six SVG files are editable source. Update both languages together.
- **Verification.** The media check validates local links, parses SVGs, checks media dimensions and duration, decodes both files and compares the six CLI decisions. Run the full browser gate with `uv run --offline --locked python tools/ci.py --m3`. Record actual results and outstanding limitations in [STATUS](../../docs/STATUS.md).

## 维护提示

从仓库根目录按上方顺序执行。仅录屏需要 Playwright、Chromium、中文字体、FFmpeg 和 ffprobe。录制使用独立临时工作区与合成模板，终端画面按真实命令输出排版。工作文件在 `var/tour`，正式生成会覆盖 `docs/media` 中的视频、动图和两份字幕。快速冒烟模式会替换工作文件，之后须重新完整录制。

人工复查首帧、字幕、故障与恢复、审核发布和两种客户端结果。检查是否露出凭据或本机隐私。修改镜头顺序后同步调整动图截取区间。更新图示时同步维护两种语言。独立用户计时、第三方 Agent 和生产环境需要分别验证。
