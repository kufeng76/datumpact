"""Compose bilingual callouts beside Chromium footage and export the README clip."""
from html import escape
import json
from pathlib import Path
import subprocess
import argparse

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("clip", choices=["tour", "migration", "versions", "studio"], default="tour", nargs="?")
clip = parser.parse_args().clip
work = Path("var/tour")
if clip != "tour":
    work /= clip
media = Path("docs/media")
media.mkdir(exist_ok=True)
video = work / "session.webm"
cues, elapsed = json.loads((work / "timeline.json").read_text())
duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", video]))
# Chromium can pad the final still frame while closing the capture.
low, high = {"tour": (160, 200), "migration": (120, 180), "versions": (90, 120), "studio": (85, 102)}[clip]
assert low <= elapsed <= high and duration >= elapsed - 0.5, (duration, elapsed)
chapters = ["The question", "Verify a zero", "From SQL", "REST + MCP"]
labels = ["提出问题", "验证零值", "制作产品", "接入应用"]
if clip == "migration":
    chapters = ["Existing SQL", "Inputs", "Publish", "Two clients"]
    labels = ["已有查询", "核对输入", "审核发布", "复用产品"]
elif clip == "versions":
    chapters = ["Paid orders", "New rule", "Activate", "Rollback"]
    labels = ["原有口径", "排除退款", "启用新版", "回滚验证"]
elif clip == "studio":
    chapters = ["The rule", "Repair SQL", "Review", "Reuse"]
    labels = ["核对口径", "辅助修正", "团队审核", "复用与回滚"]
times = [0] + [c[0] for c in cues[1:]] + [round(min(duration, elapsed), 3)]


def stamp(t):
    sec, ms = divmod(round(t * 1000), 1000)
    return f"00:{sec//60:02}:{sec%60:02},{ms:03}"


def slide(i, small):
    _, chapter, en, zh = cues[i]
    if small:
        return f"""<body style="margin:0;background:#102140;color:white;text-align:center;font:600 23px system-ui">
        <div style="padding-top:14px">{escape(en)}</div>
        <div style="color:#93dbff;font-size:20px;margin-top:4px">{escape(zh)}</div>"""
    steps = "".join(f'<span style="background:{"#67e1c2" if n <= chapter else "#344867"}"></span>'
                    for n in range(1, 5))
    return f"""<style>
    body{{margin:0;background:#09172e;color:white;font:500 26px system-ui}}
    aside{{margin-left:1440px;padding:66px 42px}}
    section{{display:flex;gap:8px;margin:54px 0 24px}}span{{height:6px;flex:1;border-radius:5px}}
    small{{letter-spacing:3px;color:#96ccff;font-size:20px;font-weight:bold}}
    h1{{font-size:43px;margin:6px 0}}h2{{font-size:28px;color:#67e1c2;margin:0 0 88px}}
    p{{font-size:33px;font-weight:600;line-height:1.32;overflow-wrap:anywhere}}
    article{{line-height:1.6;color:#c2d4ec;font-size:28px}}
    footer{{position:absolute;bottom:56px;font-size:20px;color:#98b4d2}}
    </style><aside><b>DatumPact　数契</b><section>{steps}</section>
    <small>0{chapter}　/　04</small><h1>{chapters[chapter-1]}</h1><h2>{labels[chapter-1]}</h2>
    <p>{escape(en)}</p><article>{escape(zh)}</article>
    <footer>Local demo　·　合成数据</footer></aside>"""


def frames(page, small=False):
    name = "clip" if small else "tour"
    page.set_viewport_size(dict(width=960, height=98) if small else dict(width=1920, height=1080))
    entries = []
    for i in range(4, 9) if small else range(len(cues)):
        page.set_content(slide(i, small))
        assert page.evaluate("document.body.scrollHeight <= innerHeight")
        if not small:
            assert page.locator("article").bounding_box()["y"] + page.locator("article").bounding_box()["height"] < 990
        file = f"{name}-{i}.png"
        page.screenshot(path=work / file)
        entries += [f"file {file}", f"duration {times[i+1] - times[i]:.3f}"]
    (work / f"{name}.txt").write_text("\n".join(entries + [f"file {file}", ""]))


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page()
    frames(page)
    if clip == "tour":
        frames(page, True)
    browser.close()

for lang, col in [("en", 2), ("zh-CN", 3)]:
    (media / f"{clip}.{lang}.srt").write_text("".join(
        f"{i+1}\n{stamp(times[i])} --> {stamp(times[i+1])}\n{cue[col]}\n\n"
        for i, cue in enumerate(cues)).rstrip() + "\n")
ff = ["ffmpeg", "-y", "-v", "error"]
subprocess.run([*ff, "-i", video, "-f", "concat", "-i", work / "tour.txt", "-filter_complex",
                "[0:v]trim=start=0.8,setpts=PTS-STARTPTS,tpad=start_duration=0.8:start_mode=clone[screen];"
                "[1:v]fps=15[bg];[bg][screen]overlay=0:60:shortest=1,format=yuv420p",
                "-t", str(times[-1]), "-c:v", "libx264", "-crf", "18", "-movflags", "+faststart", media / f"{clip}.mp4"], check=True)
if clip == "versions":
    # Three browser captures of the live client decisions, held for 7 seconds each.
    subprocess.run([*ff, "-framerate", "1/7", "-i", work / "results%d.png", "-filter_complex",
                    "scale=900:600:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                    "-loop", "0", "-final_delay", "700", media / "versions.gif"], check=True)
if clip == "tour":
    subprocess.run([*ff, "-ss", str(times[4]), "-t", str(times[8] + 4.8 - times[4]), "-i", video,
                "-f", "concat", "-i", work / "clip.txt", "-filter_complex",
                "[0:v]fps=6,crop=1120:532:284:234,scale=960:456:flags=lanczos,pad=960:554[ui];"
                "[ui][1:v]overlay=0:456:shortest=1,mpdecimate=max=5,split[a][b];[a]palettegen[p];"
                "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                "-fps_mode", "vfr", "-loop", "0", media / "demo.gif"], check=True)
