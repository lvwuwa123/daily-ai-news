# -*- coding: utf-8 -*-
"""公共工具：配置加载、数据校验、跨平台字体探测、路径解析。

所有生成脚本共用此模块，保证行为一致、无个人路径硬编码。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

SKILL_DIR = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- 配置 / 数据
def load_json(path: str | Path, *, what: str = "JSON") -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"找不到{what}文件：{p}")
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """加载配置；未传路径时依次尝试 SKILL_DIR/config.json、config.example.json。"""
    if config_path:
        return load_json(config_path, what="配置")
    for name in ("config.json", "config.example.json"):
        p = SKILL_DIR / name
        if p.exists():
            return load_json(p, what="配置")
    raise FileNotFoundError("未找到 config.json，请从 config.example.json 复制一份")


def load_data(data_path: str | Path | None = None) -> dict[str, Any]:
    """加载新闻数据；未传路径时尝试 SKILL_DIR/news.json。"""
    if data_path:
        return load_json(data_path, what="新闻数据")
    p = SKILL_DIR / "news.json"
    if not p.exists():
        raise FileNotFoundError(
            "未找到 news.json。请复制 news.example.json 并填入今日新闻，"
            "或用 --data 指定数据文件路径。"
        )
    return load_json(p, what="新闻数据")


def load_article_data(data_path: str | Path | None = None) -> dict[str, Any]:
    """加载文章式数据；未传路径时尝试 SKILL_DIR/article.json。"""
    if data_path:
        return load_json(data_path, what="文章数据")
    p = SKILL_DIR / "article.json"
    if not p.exists():
        raise FileNotFoundError(
            "未找到 article.json。请复制 article.example.json 并填入文章结构，"
            "或用 --data 指定数据文件路径。"
        )
    return load_json(p, what="文章数据")


REQUIRED_PAGE_FIELDS = ("tag", "title", "bullets", "narration")


def validate_article(data: dict[str, Any]) -> list[str]:
    """返回问题列表；空列表表示数据合法。文章式数据与新闻式并列，规则不同。"""
    problems: list[str] = []
    for key in ("tag", "title", "pages"):
        if not data.get(key):
            problems.append(f"缺少顶层字段：{key}")
    pages = data.get("pages") or []
    if not isinstance(pages, list) or not pages:
        problems.append("pages 必须是非空数组")
        return problems
    for i, page in enumerate(pages):
        for field in REQUIRED_PAGE_FIELDS:
            if field not in page:
                problems.append(f"第 {i + 1} 页缺少字段：{field}")
        if isinstance(page.get("bullets"), list):
            if not page["bullets"]:
                problems.append(f"第 {i + 1} 页的 bullets 不能为空")
            if len(page["bullets"]) > 5:
                problems.append(f"第 {i + 1} 页的 bullets 建议不超过 5 条")
        if isinstance(page.get("title"), str) and len(page["title"].split("\n")) > 3:
            problems.append(f"第 {i + 1} 页的 title 建议不超过 3 行")
    return problems


def require_valid_article(data: dict[str, Any]) -> None:
    problems = validate_article(data)
    if problems:
        print("文章数据校验未通过：", file=sys.stderr)
        for p in problems:
            print("  -", p, file=sys.stderr)
        raise SystemExit(2)


def resolve_out_dir(cfg: dict[str, Any], override: str | Path | None = None) -> Path:
    """解析输出目录：命令行 > 配置 > 默认 ./output（相对当前工作目录）。"""
    raw = str(override or cfg.get("output_dir") or "./output")
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = Path.cwd() / p
    p.mkdir(parents=True, exist_ok=True)
    return p


# ---------------------------------------------------------------- 数据校验
REQUIRED_NEWS_FIELDS = ("no", "category", "title", "points", "source", "narration", "body")


def validate_data(data: dict[str, Any]) -> list[str]:
    """返回问题列表；空列表表示数据合法。"""
    problems: list[str] = []
    for key in ("date", "date_tag", "news"):
        if not data.get(key):
            problems.append(f"缺少顶层字段：{key}")
    news = data.get("news") or []
    if not isinstance(news, list) or not news:
        problems.append("news 必须是非空数组")
        return problems
    for i, item in enumerate(news):
        for field in REQUIRED_NEWS_FIELDS:
            if field not in item:
                problems.append(f"第 {i + 1} 条缺少字段：{field}")
        if isinstance(item.get("points"), list) and len(item["points"]) != 3:
            problems.append(f"第 {i + 1} 条的 points 应为 3 个要点")
    return problems


def require_valid(data: dict[str, Any]) -> None:
    problems = validate_data(data)
    if problems:
        print("新闻数据校验未通过：", file=sys.stderr)
        for p in problems:
            print("  -", p, file=sys.stderr)
        raise SystemExit(2)


# ---------------------------------------------------------------- 字体探测
def _first_existing(paths: list[str]) -> str | None:
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


def detect_fonts(cfg: dict[str, Any]) -> tuple[str, str]:
    """返回 (粗体字体路径, 常规字体路径)。支持配置覆盖 + 跨平台自动探测。"""
    font_cfg = cfg.get("fonts") or {}
    bold = font_cfg.get("bold")
    regular = font_cfg.get("regular")
    if bold and bold != "auto" and os.path.exists(bold):
        if regular and regular != "auto" and os.path.exists(regular):
            return bold, regular

    # 跨平台候选
    bold_candidates = [
        "C:/Windows/Fonts/msyhbd.ttc",        # Windows 微软雅黑粗体
        "C:/Windows/Fonts/simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",  # macOS
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ]
    regular_candidates = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simsun.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ]
    b = _first_existing(bold_candidates)
    r = _first_existing(regular_candidates)
    if not b or not r:
        raise RuntimeError(
            "未能自动探测到可用中文字体。请在 config.json 的 fonts 中手动指定 bold / regular 字体路径。"
        )
    return b, r


# ---------------------------------------------------------------- 通用命令行
def add_common_args(parser) -> None:
    """给各脚本的 argparse 添加统一的 --data / --config / --out 参数。"""
    parser.add_argument("--data", help="数据 JSON 路径（新闻式默认 news.json，文章式默认 article.json）")
    parser.add_argument("--config", help="配置文件路径（默认读取 skill 目录下 config.json）")
    parser.add_argument("--out", help="输出目录（覆盖配置中的 output_dir）")
