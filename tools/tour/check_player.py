"""Check chapter navigation and actual video playback in a Chrome browser."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--url")
parser.add_argument("--channel", default="chrome", help="a browser with H.264 playback")
args = parser.parse_args()
folder = Path(__file__).resolve().parents[2] / "docs/media"
with sync_playwright() as pw:
    base = args.url or (folder / "index.html").as_uri()
    browser = pw.chromium.launch(channel=args.channel)
    for width, lang, clip in [(1280, "en", "tour"), (390, "zh", "agent")]:
        page = browser.new_page(viewport={"width": width, "height": 820})
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(base + "?lang=" + lang + "#" + clip, wait_until="domcontentloaded", timeout=60000)
        assert page.locator("video").count() == 1
        page.wait_for_function("document.querySelector('video').readyState >= 1", timeout=90000)
        assert page.locator("video").evaluate("v=>v.currentSrc").endswith(clip + ".mp4")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.click("#play")
        page.wait_for_function("document.querySelector('video').currentTime > 0.3", timeout=60000)
        files = ["tour.mp4"] * 4 + ["agent.mp4", "migration.mp4", "versions.mp4"]
        for index in [2, 3, 1, 0, 4, 5, 6]:
            button = page.locator("nav button").nth(index)
            start = int(button.get_attribute("data-time"))
            button.click()
            page.wait_for_function("""([t,file])=>{
              const v=document.querySelector('video')
              return v.currentSrc.endsWith(file) && !v.paused && v.currentTime > t && v.currentTime < t+6
            }""", arg=[start, files[index]], timeout=60000)
            if index >= 5:
                clip_name = files[index].split(".")[0]
                for track in ("en", "zh-CN"):
                    assert page.locator(f"#srt-{track}").evaluate("a=>a.getAttribute('href')", timeout=2000) == f"{clip_name}.{track}.srt"
                guide = "sql-migration" if index == 5 else "version-reuse"
                assert page.locator("#start").get_attribute("href").endswith(
                    guide + (".zh-CN" if lang == "zh" else "") + ".md")
        # Opening a different chapter in the same tab changes only the fragment.
        for fragment, expected in [("build", 66), ("clients", 123), ("zero", 25)]:
            page.goto(base + "?lang=" + lang + "#" + fragment, wait_until="domcontentloaded")
            page.wait_for_function("""t=>{
              const v=document.querySelector('video')
              return v.currentSrc.endsWith('tour.mp4') && v.readyState >= 1 &&
                v.currentTime >= t && v.currentTime < t+4
            }""", arg=expected, timeout=6000)
        assert not errors, errors
        print("PASS", width, lang, "playback and seven chapter buttons")
        page.close()
    browser.close()
