#!/usr/bin/env python3
"""重拍 README 的图：用虚构示例打开真实网页截图，再拼出封面。需要 Playwright（pip install playwright && playwright install chromium）。

    python3 tools/make_images.py
"""
import base64, shutil, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT, SERVE = ROOT / "docs/images", ROOT / "skill/scripts/serve.py"

COVER = """<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0}body{width:1600px;height:800px;font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:#302a2c;background:radial-gradient(900px 520px at 8% -8%,#ffdfe4,transparent 70%),radial-gradient(900px 560px at 100% 4%,#fbe9d3,transparent 72%),#fbf6f4;padding:54px 70px 0;overflow:hidden}
.top{display:flex;align-items:center;gap:26px}.logo{width:84px;height:84px;border-radius:25px;background:#c62f46;color:#fff;font-size:42px;font-weight:700;display:grid;place-items:center;box-shadow:0 14px 34px rgba(198,47,70,.28)}
h1{font-size:50px;font-weight:700;letter-spacing:.5px;line-height:1.25}.sub{font-size:25px;color:#71696c;margin-top:4px}
.win{margin-top:38px;height:830px;display:grid;grid-template-columns:500px 1fr;border-radius:24px 24px 0 0;overflow:hidden;background:#fff;border:1px solid #eadfe1;box-shadow:0 40px 110px rgba(90,40,50,.2)}
.chat{background:#fdfbfb;border-right:1px solid #ece5e7;padding:28px 28px 0;font-size:20px;line-height:1.65}.cap{display:flex;align-items:center;gap:9px;color:#8a8084;font-size:16px;margin-bottom:24px}.cap i{width:10px;height:10px;border-radius:50%;background:#d9cfd2}
.u{margin:0 0 20px auto;width:fit-content;max-width:88%;background:#fff1f3;border-radius:18px 5px 18px 18px;padding:12px 18px}.a{margin:0 0 26px;max-width:96%}.a b{font-weight:600}
.r{overflow:hidden;background:#faf8f9}.r img{width:100%;display:block}
</style><div class="top"><div class="logo">薯</div><div><h1>小红书创作助手</h1><p class="sub">读懂你的旧笔记，请读者先试读，再一起写下一篇</p></div></div>
<div class="win"><div class="chat"><div class="cap"><i></i><i></i><i></i>&nbsp;你常用的 AI 工具</div>
<p class="u">让我的读者读一下周五那篇</p>
<p class="a">三位都读完了。<b>下班瘫倒派</b>说「今晚就它了」。<b>先问用量派</b>卡在一处：土豆要煮到什么程度才算软。</p>
<p class="u">那句帮我改改</p>
<p class="a">写了一条建议，把「边角变软」换成「能用筷子扎进去」。你平时不是这么试的话，就别用。</p>
<p class="a" style="color:#71696c">右半屏已经更新，点「采用」才会放进稿子。</p></div>
<div class="r"><img src="data:image/png;base64,__SHOT__"></div></div>"""


FRAME = """<!doctype html><meta charset="utf-8"><style>*{margin:0}body{display:inline-block;padding:26px 30px;background:linear-gradient(120deg,#fde9ec,#fbf0e4)}
img{display:block;width:__W__px;border-radius:14px;box-shadow:0 0 0 1px rgba(120,60,70,.1),0 14px 34px rgba(90,40,50,.13)}</style><img src="data:image/png;base64,__SHOT__">"""


def main():
    tmp = Path(tempfile.mkdtemp())
    vault = tmp / "vault"
    shutil.copytree(ROOT / "skill/examples/sample-vault", vault)
    run = lambda *a: subprocess.run([sys.executable, str(SERVE), "--vault", str(vault), *a], capture_output=True, text=True).stdout  # noqa: E731
    url = run("--ensure", "--port", "9500").split()[1]
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()

            def page(w, h):
                pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2, locale="zh-CN")
                pg.goto(url)
                pg.wait_for_selector(".steps")
                return pg

            def tab(pg, name):
                pg.click(f"#tabs [data-tab={name}]")
                pg.mouse.move(0, 0)

            def frame(png, width, name):
                """给局部图垫上浅色底，放在 README 里不会和正文混在一起。"""
                pg = b.new_page(viewport={"width": int(width) + 60, "height": 200}, device_scale_factor=2)
                pg.set_content(FRAME.replace("__W__", str(int(width))).replace("__SHOT__", base64.b64encode(png).decode()))
                pg.wait_for_timeout(200)
                pg.locator("body").screenshot(path=str(OUT / name))

            def crop(pg, first, last, name, pad=16, width=None):
                """从 first 的上沿截到 last 的下沿，宽度默认是整张卡片。"""
                pg.add_style_tag(content="header,.toc{position:static!important}")
                pg.evaluate("scrollTo(0,0)")
                a, z, c = pg.locator(first).first.bounding_box(), pg.locator(last).last.bounding_box(), pg.locator("main article, main .card").first.bounding_box()
                w = width or c["width"] - 4
                frame(pg.screenshot(full_page=True, clip={"x": c["x"] + 2, "y": a["y"] - pad, "width": w, "height": z["y"] + z["height"] - a["y"] + 2 * pad}), w, name)

            pg = page(860, 900)
            tab(pg, "report")
            pg.locator('[data-toc="优势"] details').first.evaluate("d => d.open = true")
            pg.locator('[data-toc="优势"] details').last.evaluate("d => d.open = true")
            crop(pg, '[data-toc="优势"] h2', '[data-toc="优势"] .claim', "report.png")
            tab(pg, "panel")
            pg.locator(".msg details").first.evaluate("d => d.open = true")
            crop(pg, "main article section:nth-of-type(2) h2", "main article section:nth-of-type(2) .msg >> nth=2", "panel.png", width=430)
            pg = page(1080, 900)
            tab(pg, "write")
            pg.click('[data-open="draft:friday"]')
            pg.wait_for_timeout(200)
            s = pg.locator(".sug").first.bounding_box()
            frame(pg.screenshot(clip={"x": s["x"], "y": s["y"], "width": s["width"], "height": s["height"]}), s["width"], "write.png")
            shot = page(958, 830)
            tab(shot, "write")
            shot.click('[data-open="draft:friday"]')
            shot.wait_for_timeout(200)
            img = base64.b64encode(shot.screenshot()).decode()
            cover = b.new_page(viewport={"width": 1600, "height": 800}, device_scale_factor=1.25)
            cover.set_content(COVER.replace("__SHOT__", img))
            cover.wait_for_timeout(300)
            cover.screenshot(path=str(OUT / "cover.png"))
            b.close()
    finally:
        run("--stop")
        shutil.rmtree(tmp, ignore_errors=True)
    for f in sorted(OUT.glob("*.png")):
        print(f.name, f"{f.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
