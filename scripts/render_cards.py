#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将笔记内容渲染为小红书竖版卡片 (1080x1920) 并截图。

输入 content.json 结构：
{
  "kicker": "AI 助手使用指南",
  "emoji": "🤖",
  "title": "WorkBuddy",
  "title_hl": "10 个上手技巧",
  "subtitle": "每个技巧配一个真实可落地的案例",
  "tags": ["#WorkBuddy","#AI工具","#效率提升","#提示词"],
  "foot": "基于官方《10 个上手技巧》整理",
  "tips": [
    {"n":1,"title":"","sub":"","scene":"","wrong":"","prompt":"","why":"","img":"img/tip1.png"},
    ...
  ]
}
每个 tip 的 "img" 字段为相对于 --out 目录的图片路径（可选；缺省则纯文字卡）。

用法:
  python3 render_cards.py --content content.json --out ./outputs/xhs [--chrome /path/to/chrome]
"""
import os, html, subprocess, json, argparse, sys

W, H = 1080, 1920

def find_chrome(cli=None):
    if cli and os.path.exists(cli):
        return cli
    cands = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
    ]
    for c in cands:
        if os.path.exists(c):
            return c
    # rod 管理的最新 chromium
    rod = os.path.expanduser("~/.cache/rod/browser")
    if os.path.isdir(rod):
        for s in sorted(os.listdir(rod), reverse=True):
            p = os.path.join(rod, s, "Chromium.app/Contents/MacOS/Chromium")
            if os.path.exists(p):
                return p
    raise SystemExit("❌ 未找到浏览器，请用 --chrome 指定 Chrome/Chromium 路径")

def esc(s):
    return html.escape(s or "")

def tip_html(t, img_path=None):
    shot = ""
    if img_path and os.path.exists(img_path):
        shot = f'<div class="shot"><img src="file://{img_path}"></div>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:{W}px;height:{H}px;background:#0f1115;color:#e6e9ef;
font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;overflow:hidden}}
.wrap{{width:{W}px;height:{H}px;padding:44px 56px;display:flex;flex-direction:column}}
.head{{display:flex;align-items:center;gap:20px;margin-bottom:8px}}
.badge{{flex:0 0 auto;width:68px;height:68px;border-radius:18px;
background:linear-gradient(135deg,#4f8cff,#2dd4bf);color:#fff;font-weight:800;
font-size:32px;display:flex;align-items:center;justify-content:center}}
.head h1{{font-size:35px;line-height:1.15}}
.sub{{color:#2dd4bf;font-size:21px;font-weight:700;margin:2px 0 10px}}
.shot{{margin:0 0 12px}}
.shot img{{display:block;max-width:100%;max-height:440px;width:auto;height:auto;margin:0 auto;
border-radius:14px;border:1px solid #2a2f3a;box-shadow:0 8px 24px rgba(0,0,0,.35)}}
.label{{font-size:18px;font-weight:800;letter-spacing:1px;color:#9aa3b2;text-transform:uppercase;margin:8px 0 4px}}
.scene{{background:#1f232c;border-radius:12px;padding:11px 15px;font-size:21px;line-height:1.42;color:#cfd6e2}}
.block{{border-radius:12px;padding:10px 14px;margin-top:9px;font-size:20px;line-height:1.42}}
.wrong{{background:rgba(255,107,107,.12);border:1px solid rgba(255,107,107,.4);color:#ffb3b3}}
.right{{background:rgba(81,207,102,.1);border:1px solid rgba(81,207,102,.4);color:#bdf3c6}}
.block .t{{font-weight:800;display:block;margin-bottom:3px;font-size:21px}}
.prompt{{background:#0b0d11;border:1px solid #2a2f3a;border-radius:10px;padding:10px 13px;margin-top:9px;
font-family:"SF Mono",Menlo,Consolas,monospace;font-size:18px;line-height:1.38;color:#cfe3ff;white-space:pre-wrap}}
.why{{background:rgba(79,140,255,.08);border-left:4px solid #4f8cff;border-radius:8px;padding:9px 13px;margin-top:9px;font-size:20px;line-height:1.42;color:#9aa3b2}}
.foot{{margin-top:auto;text-align:center;color:#5b6170;font-size:18px}}
</style></head><body><div class="wrap">
<div class="head"><div class="badge">{t['n']}</div><h1>{esc(t['title'])}</h1></div>
<div class="sub">{esc(t['sub'])}</div>
{shot}
<div class="label">真实场景</div>
<div class="scene">{esc(t['scene'])}</div>
<div class="block wrong"><span class="t">❌ 错误做法</span>{esc(t['wrong'])}</div>
<div class="block right"><span class="t">✅ 正确做法（照抄提示词）</span></div>
<div class="prompt">{esc(t['prompt'])}</div>
<div class="why">💡 {esc(t['why'])}</div>
<div class="foot">{esc(D.get('foot',''))} · {t['n']}/{len(TIPS)}</div>
</div></body></html>"""

def cover_html():
    tags = "".join(f'<span class="tag">{esc(x)}</span>' for x in D.get("tags", []))
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:{W}px;height:{H}px;background:radial-gradient(120% 80% at 50% 0%,#1b2740 0%,#0f1115 60%);color:#e6e9ef;
font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;overflow:hidden}}
.wrap{{width:{W}px;height:{H}px;padding:0 70px;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center}}
.kicker{{color:#2dd4bf;font-size:28px;font-weight:800;letter-spacing:4px;margin-bottom:26px}}
.emoji{{font-size:120px;margin-bottom:20px}}
h1{{font-size:82px;line-height:1.18;font-weight:800;letter-spacing:1px}}
h1 .hl{{background:linear-gradient(135deg,#4f8cff,#2dd4bf);-webkit-background-clip:text;background-clip:text;color:transparent}}
.sub{{color:#9aa3b2;font-size:30px;line-height:1.6;margin-top:30px;max-width:840px}}
.tags{{margin-top:46px;display:flex;gap:16px;flex-wrap:wrap;justify-content:center}}
.tag{{background:#181b22;border:1px solid #2a2f3a;border-radius:999px;padding:12px 26px;font-size:25px;color:#cfd6e2}}
.foot{{position:absolute;bottom:54px;color:#5b6170;font-size:22px}}
</style></head><body><div class="wrap">
<div class="kicker">{esc(D.get('kicker',''))}</div>
<div class="emoji">{esc(D.get('emoji','🤖'))}</div>
<h1>{esc(D.get('title',''))}<br><span class="hl">{esc(D.get('title_hl',''))}</span></h1>
<div class="sub">{esc(D.get('subtitle',''))}</div>
<div class="tags">{tags}</div>
<div class="foot">{esc(D.get('foot',''))}</div>
</div></body></html>"""

def screenshot(chrome, html_path, png_path):
    html_path = os.path.abspath(html_path)
    png_path = os.path.abspath(png_path)
    subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
                    "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--allow-file-access-from-files",
                    f"--window-size={W},{H}", f"--screenshot={png_path}",
                    "file://" + html_path], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def main():
    global D, TIPS
    ap = argparse.ArgumentParser()
    ap.add_argument("--content", required=True, help="content.json 路径")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--chrome", default=None, help="Chrome/Chromium 二进制路径（可选）")
    args = ap.parse_args()

    D = json.load(open(args.content, encoding="utf-8"))
    TIPS = D.get("tips", [])
    chrome = find_chrome(args.chrome)
    print("🌐 使用浏览器:", chrome)

    out = args.out
    html_dir = os.path.join(out, "html")
    os.makedirs(html_dir, exist_ok=True)

    # 封面
    cov = os.path.join(html_dir, "cover.html")
    open(cov, "w", encoding="utf-8").write(cover_html())
    cov_png = os.path.join(out, "cover.png")
    screenshot(chrome, cov, cov_png)
    print("cover ->", cov_png)

    # 技巧卡
    for t in TIPS:
        img = t.get("img")
        img_path = None
        if img:
            cand = img if os.path.isabs(img) else os.path.join(out, img)
            if os.path.exists(cand):
                img_path = os.path.abspath(cand)
        hp = os.path.join(html_dir, f"tip{t['n']}.html")
        open(hp, "w", encoding="utf-8").write(tip_html(t, img_path))
        pp = os.path.join(out, f"tip{t['n']}.png")
        screenshot(chrome, hp, pp)
        tag = f" (配图:{os.path.basename(img_path)})" if img_path else " (无配图)"
        print(f"tip{t['n']} ->", pp, tag)

    print(f"✅ DONE: {len(TIPS)+1} 张图片已生成到 {out}")

if __name__ == "__main__":
    main()
