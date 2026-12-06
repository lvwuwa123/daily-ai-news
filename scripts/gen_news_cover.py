# -*- coding: utf-8 -*-
"""生成公众号横版封面（标准格式：深蓝紫夜色 + 点阵网格 + 青色横线）。

用法：
    python gen_news_cover.py --data news.json --config config.json
    python gen_news_cover.py --data news.json --out ./output
"""
from __future__ import annotations

import argparse
import os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

from common import load_data, load_config, detect_fonts, resolve_out_dir, require_valid, add_common_args


def build_cover(data: dict, cfg: dict, out_dir) -> str:
    cover_cfg = cfg.get("cover") or {}
    W = int(cover_cfg.get("width", 1175))
    H = int(cover_cfg.get("height", 500))
    # 以 1175×500 为基准等比缩放，改尺寸也不破坏版式
    S = W / 1175.0
    f = lambda size: int(size * S)

    # 配色（可用配置覆盖）
    pal = cfg.get("palette") or {}
    BG = tuple(pal.get("bg", [8, 12, 24]))
    CYAN = tuple(pal.get("cyan", [0, 212, 255]))
    WHITE = tuple(pal.get("white", [240, 244, 252]))
    GRAY = tuple(pal.get("gray", [150, 166, 192]))
    DOT = tuple(pal.get("dot", [14, 20, 38]))
    FB, FR = detect_fonts(cfg)

    date_str = data["date"]
    if data.get("weekday"):
        date_str = f"{data['date']} · {data['weekday']}"
    keywords = data.get("cover_keywords") or data.get("headline") or "每日AI早报"
    brand = cfg.get("brand") or {}
    eyebrow = brand.get("eyebrow", "DAILY AI BRIEF")
    main_title = brand.get("main_title", "每日AI早报")
    headline = data.get("headline", "10件大事，一文速览")

    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    for gx in range(f(30), W, f(44)):
        for gy in range(f(30), H, f(44)):
            d.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=DOT)

    d.line([(f(60), f(52)), (W - f(60), f(52))], fill=CYAN, width=max(2, f(4)))
    d.text((f(60), f(96)), eyebrow, font=ImageFont.truetype(FR, f(26)), fill=GRAY)
    d.text((f(60), f(150)), main_title, font=ImageFont.truetype(FB, f(110)), fill=WHITE)
    d.text((f(60), f(300)), date_str, font=ImageFont.truetype(FB, f(42)), fill=CYAN)
    d.text((f(60), f(380)), headline, font=ImageFont.truetype(FR, f(38)), fill=GRAY)
    d.text((W - f(60), H - f(70)), keywords, font=ImageFont.truetype(FR, f(24)),
           fill=tuple(pal.get("dim", [70, 86, 112])), anchor="ra")

    tag = data.get("date_iso") or datetime.now().strftime("%Y%m%d")
    out = out_dir / f"news_cover_{tag}.jpg"
    im.save(out, quality=90)
    return str(out)


def main() -> None:
    ap = argparse.ArgumentParser(description="生成公众号封面")
    add_common_args(ap)
    args = ap.parse_args()

    data = load_data(args.data)
    require_valid(data)
    cfg = load_config(args.config)
    out_dir = resolve_out_dir(cfg, args.out)

    path = build_cover(data, cfg, out_dir)
    print("COVER", path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main()
