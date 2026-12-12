# -*- coding: utf-8 -*-
"""从 news.json 渲染公众号文章：Markdown 纯文本版 + HTML 内联排版版。

排版风格参照 36氪《9点1氪》快讯式：串烧主标题 + 日期 + 整理署名，
开头「今日要闻」编号速览列表，随后每条「编号标题 + 正文 + （来源）」依次展开。
不含分类标签 / 数据卡片 / 犀利点评 / END OF EDITION 落款。

所有新增字段（digest_headline / author）均为可选，缺省时自动从既有字段
兜底（digest_headline 取 abstract 的串烧部分，author 取配置或默认「爪哇手记」），
老数据无需改动即可渲染成新风格。

HTML 版可直接粘贴进公众号编辑器或作为言序 compose_article 的 blocks 来源。
用法：
    python render_article.py --data news.json --config config.json
"""
from __future__ import annotations

import argparse
import html as html_mod
from pathlib import Path

from common import load_data, load_config, resolve_out_dir, require_valid, add_common_args

# 简洁快讯式浅色主题（区别于深色封面/视频）。
_T = {
    "ink": "#1a1a1a",        # 标题近黑
    "body": "#333333",       # 正文深灰
    "sub": "#888888",        # 次要信息（日期/来源/署名）
    "line": "#e8e8e8",       # 分隔线
    "list_bg": "#fafafa",    # 要闻速览底
    "accent": "#c0392b",     # 编号强调（9点1氪式红）
}


def esc(s: str) -> str:
    return html_mod.escape(s or "")


def _brand_text(data: dict, cfg: dict) -> tuple[str, str, str]:
    """返回 (栏目名, 串烧标题, 整理署名)。data 优先，config 兜底。"""
    brand = cfg.get("brand") or {}
    column = str(data.get("column_name") or brand.get("main_title") or "每日AI早报").strip()
    digest = str(data.get("digest_headline") or "").strip()
    if not digest:
        abstract = str(data.get("abstract") or "").strip()
        digest = abstract.split("……")[0].strip() if "……" in abstract else abstract
    if not digest:
        digest = str(data.get("headline") or "今日10件大事").strip()
    author = str(data.get("author") or brand.get("author") or "爪哇手记").strip()
    return column, digest, author


def _date_line(data: dict) -> str:
    """如：2026年12月12日 星期六。缺年月日时退回 date/date_tag。"""
    import re
    iso = str(data.get("date_iso") or "")
    date = data.get("date") or iso
    weekday = data.get("weekday") or ""
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", iso)
    if m:
        date = f"{m.group(1)}年{int(m.group(2))}月{int(m.group(3))}日"
    return f"{date} {weekday}".strip() if weekday else date


def _source_plain(item: dict) -> str:
    """把「来源：A / B」规范成括号内容「A / B」。"""
    s = str(item.get("source") or "").strip()
    for pre in ("来源：", "来源:", "来源 "):
        if s.startswith(pre):
            s = s[len(pre):].strip()
            break
    return s


def _flash_title(item: dict) -> str:
    """36氪式「标题即事实」完整陈述句；缺省回退到短 title。"""
    return str(item.get("flash_title") or item.get("title") or "").strip()


def _digest_items(data: dict) -> list[tuple[str, str]]:
    """要闻速览 [(no, flash_title)]。"""
    return [(str(it.get("no", "")).strip(), _flash_title(it))
            for it in (data.get("news") or [])]


def build_markdown(data: dict, cfg: dict) -> str:
    column, digest, author = _brand_text(data, cfg)
    lines: list[str] = []

    # 串烧主标题 + 日期 + 整理署名
    lines.append(f"# {column}：{digest}")
    lines.append("")
    lines.append(f"{_date_line(data)}　｜　整理丨{author}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # 要闻速览列表
    lines.append("## 今日要闻")
    lines.append("")
    for no, title in _digest_items(data):
        lines.append(f"- **{no}** {title}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # 逐条快讯
    for item in data["news"]:
        lines.append(f"**{item['no']} {_flash_title(item)}**")
        lines.append("")
        lines.append(item["body"])
        lines.append("")
        lines.append(f"*（{_source_plain(item)}）*")
        lines.append("")
        lines.append("---")
        lines.append("")

    if data.get("disclaimer"):
        lines.append(f"*{data['disclaimer']}*")
        lines.append("")
    return "\n".join(lines)


def build_html(data: dict, cfg: dict) -> str:
    column, digest, author = _brand_text(data, cfg)
    t = _T
    title = data.get("article_title") or f"{data['date']}AI早报：{data.get('headline', '10件大事，一文速览')}"

    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        f"<title>{esc(title)}</title>",
        "</head><body>",
        f"<div style='max-width:680px;margin:0 auto;padding:6px 4px;color:{t['body']};"
        "font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;line-height:1.9;font-size:15px;'>",
        # 串烧主标题
        f"<h1 style='font-size:22px;font-weight:800;color:{t['ink']};line-height:1.5;margin:6px 0 10px;'>"
        f"{esc(column)}：{esc(digest)}</h1>",
        f"<div style='font-size:13px;color:{t['sub']};margin-bottom:16px;'>"
        f"{esc(_date_line(data))}　｜　整理丨{esc(author)}</div>",
        f"<div style='border-top:1px solid {t['line']};margin:14px 0;'>",
        # 要闻速览
        "<div style='font-size:17px;font-weight:800;color:%s;margin:18px 0 10px;'>今日要闻</div>" % t["ink"],
        f"<div style='background:{t['list_bg']};border-radius:8px;padding:10px 16px;margin-bottom:8px;'>",
    ]
    for no, ttl in _digest_items(data):
        parts.append(
            f"<div style='font-size:15px;line-height:2;color:{t['body']};'>"
            f"<span style='color:{t['accent']};font-weight:700;'>{esc(no)}</span>　{esc(ttl)}</div>"
        )
    parts.append("</div>")
    parts.append(f"<div style='border-top:1px solid {t['line']};margin:16px 0;'>")

    # 逐条快讯
    for item in data["news"]:
        parts.append("<div style='margin:22px 0;'>")
        parts.append(
            f"<div style='font-size:17px;font-weight:800;color:{t['ink']};line-height:1.55;margin-bottom:8px;'>"
            f"{esc(item['no'])} {esc(_flash_title(item))}</div>"
        )
        parts.append(f"<div style='color:{t['body']};'>{esc(item['body'])}</div>")
        parts.append(f"<div style='color:{t['sub']};font-size:13px;margin-top:8px;'>（{esc(_source_plain(item))}）</div>")
        parts.append("</div>")
        parts.append(f"<div style='border-top:1px solid {t['line']};margin:14px 0;'>")

    if data.get("disclaimer"):
        parts.append(f"<div style='text-align:center;color:{t['sub']};font-size:12px;margin-top:20px;'>{esc(data['disclaimer'])}</div>")
    parts.append("</div></body></html>")
    return "\n".join(parts)


def build_blocks(data: dict, cfg: dict) -> list[dict]:
    """生成言序 compose_article 所需的 blocks 结构（9点1氪快讯式）。"""
    column, digest, author = _brand_text(data, cfg)
    blocks: list[dict] = []

    blocks.append({"type": "lead", "content": f"{column}：{digest}\n{_date_line(data)}　｜　整理丨{author}"})

    # 要闻速览（用 paragraph 承载多行编号列表，兼容性最稳）
    digest_lines = "\n".join(f"{no}　{ttl}" for no, ttl in _digest_items(data))
    blocks.append({"type": "heading", "content": "今日要闻"})
    if digest_lines:
        blocks.append({"type": "paragraph", "content": digest_lines})

    for item in data["news"]:
        blocks.append({"type": "heading", "content": f"{item['no']} {_flash_title(item)}"})
        blocks.append({"type": "paragraph", "content": item["body"]})
        blocks.append({"type": "paragraph", "content": f"（{_source_plain(item)}）"})

    if data.get("disclaimer"):
        blocks.append({"type": "paragraph", "content": data["disclaimer"]})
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
    md_path.write_text(build_markdown(data, cfg), encoding="utf-8")

    html_path = out_dir / f"{prefix}{tag}_公众号文章.html"
    html_path.write_text(build_html(data, cfg), encoding="utf-8")

    blocks_path = out_dir / f"{prefix}{tag}_blocks.json"
    import json
    blocks_path.write_text(json.dumps(build_blocks(data, cfg), ensure_ascii=False, indent=2), encoding="utf-8")

    titles_path = out_dir / f"{prefix}{tag}_标题标签.md"
    titles_path.write_text(build_titles_md(data), encoding="utf-8")

    print("ARTICLE", md_path, html_path, blocks_path, titles_path, sep="\n  ")


if __name__ == "__main__":
    main()
