# -*- coding: utf-8 -*-
"""从 news.json 渲染公众号文章：Markdown 纯文本版 + HTML 内联排版版。

HTML 版可直接粘贴进公众号编辑器或作为言序 compose_article 的 blocks 来源。
用法：
    python render_article.py --data news.json --config config.json
"""
from __future__ import annotations

import argparse
import html as html_mod
from pathlib import Path

from common import load_data, load_config, resolve_out_dir, require_valid, add_common_args


def esc(s: str) -> str:
    return html_mod.escape(s or "")


def build_markdown(data: dict) -> str:
    lines: list[str] = []
    brand = (data.get("brand") or {})
    title = data.get("article_title") or f"{data['date']}AI早报：{data.get('headline', '10件大事，一文速览')}"
    lines.append(f"# {title}")
    lines.append("")
    if data.get("abstract"):
        lines.append(f"> 摘要：{data['abstract']}")
        lines.append("")
    if data.get("lead"):
        lines.append(data["lead"])
        lines.append("")
    for item in data["news"]:
        lines.append(f"## {item['no']} {item['category']}｜{item['title']}")
        lines.append("")
        lines.append(item["body"])
        lines.append("")
        lines.append(f"*{item['source']}*")
        lines.append("")
    if data.get("closing"):
        lines.append("## 写在最后")
        lines.append("")
        lines.append(data["closing"])
        lines.append("")
    if data.get("disclaimer"):
        lines.append(f"*{data['disclaimer']}*")
        lines.append("")
    return "\n".join(lines)


def build_html(data: dict, palette: dict) -> str:
    p = lambda key, default: palette.get(key, default)
    bg = p("bg", [8, 12, 24]); cyan = p("cyan", [0, 212, 255]); gold = p("gold", [245, 197, 66])
    white = p("white", [240, 244, 252]); gray = p("gray", [150, 166, 192])
    rgb = lambda c: f"rgb({c[0]},{c[1]},{c[2]})"

    title = data.get("article_title") or f"{data['date']}AI早报：{data.get('headline', '10件大事，一文速览')}"
    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        f"<title>{esc(title)}</title>",
        "<style>",
        f"body{{margin:0;padding:20px;background:{rgb(bg)};color:{rgb(white)};",
        "font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;line-height:1.8;}",
        f".wrap{{max-width:680px;margin:0 auto;}} h1{{font-size:26px;color:{rgb(white)};",
        f"border-bottom:3px solid {rgb(cyan)};padding-bottom:14px;}}",
        f"h2{{font-size:19px;color:{rgb(gold)};margin-top:34px;}}",
        f"p{{font-size:15px;color:{rgb(white)};}} .lead{{color:{rgb(gray)};font-size:15px;}}",
        f"blockquote{{border-left:3px solid {rgb(cyan)};margin:14px 0;padding:6px 16px;",
        f"color:{rgb(gray)};font-size:14px;background:rgba(255,255,255,.03);}}",
        f".src{{color:{rgb(gray)};font-size:13px;font-style:italic;}}",
        "</style></head><body><div class='wrap'>",
        f"<h1>{esc(title)}</h1>",
    ]
    if data.get("abstract"):
        parts.append(f"<blockquote>摘要：{esc(data['abstract'])}</blockquote>")
    if data.get("lead"):
        parts.append(f"<p class='lead'>{esc(data['lead'])}</p>")
    for item in data["news"]:
        parts.append(f"<h2>{esc(item['no'])} {esc(item['category'])}｜{esc(item['title'])}</h2>")
        parts.append(f"<p>{esc(item['body'])}</p>")
        parts.append(f"<p class='src'>{esc(item['source'])}</p>")
    if data.get("closing"):
        parts.append(f"<h2>写在最后</h2><p>{esc(data['closing'])}</p>")
    if data.get("disclaimer"):
        parts.append(f"<blockquote>{esc(data['disclaimer'])}</blockquote>")
    parts.append("</div></body></html>")
    return "\n".join(parts)


def build_blocks(data: dict) -> list[dict]:
    """生成言序 compose_article 所需的 blocks 结构（供可选推送使用）。"""
    blocks: list[dict] = []
    if data.get("lead"):
        blocks.append({"type": "lead", "content": data["lead"]})
    for item in data["news"]:
        blocks.append({"type": "heading", "content": f"{item['no']} {item['category']}｜{item['title']}"})
        blocks.append({"type": "paragraph", "content": item["body"]})
        blocks.append({"type": "quote", "content": item["source"]})
    if data.get("closing"):
        blocks.append({"type": "heading", "content": "写在最后"})
        blocks.append({"type": "paragraph", "content": data["closing"]})
    if data.get("disclaimer"):
        blocks.append({"type": "quote", "content": data["disclaimer"]})
    blocks.append({"type": "end", "data": {"text": "END"}})
    return blocks


def build_titles_md(data: dict) -> str:
    """生成视频号推荐标题 + 话题标签的 Markdown。"""
    lines = ["# 视频号推荐标题与话题标签", ""]
    titles = data.get("titles") or {}
    for group, items in titles.items():
        lines.append(f"**{group}**")
        for t in items:
            lines.append(f"- {t}")
        lines.append("")
    if data.get("recommended"):
        lines.append(f"推荐组合：{data['recommended']}")
        lines.append("")
    if data.get("hashtags"):
        lines.append(f"话题标签：{data['hashtags']}")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="渲染公众号文章（Markdown + HTML）")
    add_common_args(ap)
    args = ap.parse_args()
    data = load_data(args.data); require_valid(data)
    cfg = load_config(args.config)
    out_dir = resolve_out_dir(cfg, args.out)

    tag = data.get("date_tag") or data.get("date_iso") or "article"
    prefix = (cfg.get("brand") or {}).get("output_prefix", "每日AI早报")

    md_path = out_dir / f"{prefix}{tag}_公众号文章.md"
    md_path.write_text(build_markdown(data), encoding="utf-8")

    html_path = out_dir / f"{prefix}{tag}_公众号文章.html"
    html_path.write_text(build_html(data, cfg.get("palette") or {}), encoding="utf-8")

    titles_path = out_dir / f"{prefix}{tag}_标题标签.md"
    titles_path.write_text(build_titles_md(data), encoding="utf-8")

    print("ARTICLE", md_path, html_path, titles_path, sep="\n  ")


if __name__ == "__main__":
    main()
