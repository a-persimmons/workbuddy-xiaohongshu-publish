#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 WorkBuddy 技巧 HTML 提取文案 + 官方配图 -> content.json（供 render_cards.py 使用）。

要点：保留 HTML 里每个技巧的官方配图（<img base64>），之前漏掉它会导致卡片"和没更新一样"。

用法:
  python3 extract_xhs.py --html <源.html> --out <输出目录>
    --out 下会生成 content.json 与 img/ 目录（9 张配图；无图技巧 img=None）
"""
import re, json, os, base64, argparse

def clean(s):
    s = re.sub(r'<br\s*/?>', '\n', s)
    s = re.sub(r'<[^>]+>', '', s)
    return s.strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True, help="源 HTML 文件")
    ap.add_argument("--out", required=True, help="输出目录（content.json + img/ 放这里）")
    args = ap.parse_args()

    html = open(args.html, encoding="utf-8").read()
    out = args.out
    img_dir = os.path.join(out, "img")
    os.makedirs(img_dir, exist_ok=True)

    parts = re.split(r'<!--\s*(\d+)\s*-->', html)
    tips = []
    for i in range(1, len(parts) - 1, 2):
        n = int(parts[i])
        b = parts[i + 1].split('<!--')[0].split('<footer>')[0]
        g = lambda pat: re.search(pat, b, re.S)
        h2 = g(r'<h2>(.*?)</h2>')
        sub = g(r'tip-sub">(.*?)</p>')
        scene = g(r'class="scene">(.*?)</div>')
        wrong = g(r'class="wrong">(.*?)</div>')
        prompt = g(r'class="prompt">(.*?)</div>')
        why = g(r'class="why">(.*?)</div>')
        tip = {
            "n": n,
            "title": clean(h2.group(1)) if h2 else "",
            "sub": clean(sub.group(1)) if sub else "",
            "scene": clean(scene.group(1)) if scene else "",
            "wrong": clean(wrong.group(1)) if wrong else "",
            "prompt": clean(prompt.group(1)) if prompt else "",
            "why": clean(why.group(1)) if why else "",
            "img": None,
        }
        # 官方配图（第一张 base64 图）
        im = re.search(r'<img[^>]*src="(data:image/([^;]+);base64,([^"]+))"', b)
        if im:
            ext = "png" if im.group(2) == "png" else "jpg"
            data = base64.b64decode(im.group(3))
            p = os.path.join(img_dir, f"tip{n}.{ext}")
            open(p, "wb").write(data)
            tip["img"] = os.path.relpath(p, out)
        tips.append(tip)

    tips.sort(key=lambda t: t["n"])

    data = {
        "kicker": "AI 助手使用指南",
        "emoji": "🤖",
        "title": "WorkBuddy",
        "title_hl": "10 个上手技巧",
        "subtitle": "每个技巧配一个真实可落地的案例，直接照抄就能用 →",
        "tags": ["#WorkBuddy", "#AI工具", "#效率提升", "#提示词", "#职场干货"],
        "foot": "基于官方《10 个上手技巧》整理 · 共 10 页",
        "tips": tips,
    }
    out_json = os.path.join(out, "content.json")
    json.dump(data, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    n_img = sum(1 for t in tips if t["img"])
    print(f"✅ 提取 {len(tips)} 条技巧（含 {n_img} 张配图）-> {out_json}")

if __name__ == "__main__":
    main()
