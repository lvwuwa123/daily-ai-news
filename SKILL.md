---
name: daily-ai-news
description: Generate a complete daily AI news digest from a single structured news.json — including a WeChat public-account article (Markdown + HTML), a vertical short-video (silent + dubbed versions), a cover image, and video-title/hashtag suggestions. This skill should be used when the user asks to run a daily AI news task, produce an AI morning briefing, create a 公众号 AI 早报, generate a 视频号 news video, or batch-produce multi-format content from a list of news items. Optionally push the article draft to a WeChat account via the 言序 (yanxu) connector when configured.
agent_created: true
version: 1.0.0
---

# Daily AI News

## Purpose

Turn one structured `news.json` into a full set of daily-AI-news deliverables. All generation is data-driven: the same JSON produces the article, cover, video, and titles. No personal paths, account IDs, or font paths are hard-coded — everything lives in configuration.

## When to Use

- The user says "执行每日AI新闻任务" / "生成今日AI早报" / "AI早报" / "run daily AI news".
- The user wants a 公众号 article + 视频号 video + cover generated together from a news list.
- The user wants to batch-produce multi-format content from structured news data.

## Core Principle

**One `news.json` drives everything.** Gather and verify the news first, write it into `news.json`, then run the scripts. Never hard-code news content into scripts.

## Workflow

### Step 1 — Prepare configuration (first run only)

Copy `config.example.json` to `config.json` and fill in personal values (output directory, brand name, fonts, optional publish account). Copy `news.example.json` to `news.json`. See `references/configuration.md` for every field.

### Step 2 — Gather and verify news

Search the web for the day's AI news. Cross-verify each item with multiple sources. Produce **10 items** by default, each with: `no`, `category`, `title`, `points` (3), `source`, `narration` (spoken script for TTS), `body` (full article paragraph). Fill top-level fields (`date`, `weekday`, `date_tag`, `headline`, `abstract`, `lead`, `cover_keywords`, `closing`, `titles`, `hashtags`, etc.). Write the result to `news.json`. Read `references/workflow.md` for the full SOP and quality rules.

### Step 3 — Render article and titles

```bash
python scripts/render_article.py --data news.json --config config.json
```

Produces `<prefix><tag>_公众号文章.md`, `.html`, and `_标题标签.md` in the output directory. The HTML version is paste-ready for the WeChat editor.

### Step 4 — Generate cover and video

```bash
python scripts/gen_news_cover.py --data news.json --config config.json
python scripts/gen_news_video.py --data news.json --config config.json
python scripts/build_news_audio.py --data news.json --config config.json
```

These produce the horizontal cover JPG, the silent vertical MP4, and the dubbed MP4. Scene count and duration scale automatically with the number of news items. Dubbed audio needs network access (edge-tts); the silent video and cover work fully offline.

### Step 5 — Optional: push article draft to WeChat

If `config.json` has `publish.enabled: true` and a 言序 (yanxu) connector is available, use the yanxu tools to publish the draft. Read `references/configuration.md` → "Publishing" for the exact tool sequence. If not configured, skip — the Markdown/HTML article files are already complete deliverables.

### Step 6 — Output video titles and hashtags

Read `<prefix><tag>_标题标签.md` and present the title candidates (疑问钩子 / 干货速览 / 反差冲突) plus one recommended combination and the hashtags to the user.

## Dependencies

Install once: `pip install -r requirements.txt` (Pillow, imageio-ffmpeg, edge-tts). Fonts are auto-detected across Windows/macOS/Linux; override in config if detection fails.

## Resources

- `scripts/common.py` — shared config/data loading, validation, cross-platform font detection.
- `scripts/render_article.py` — Markdown + HTML article and title/hashtag rendering.
- `scripts/gen_news_cover.py` — horizontal cover image.
- `scripts/gen_news_video.py` — silent vertical video.
- `scripts/build_news_audio.py` — TTS + BGM dubbed video.
- `references/workflow.md` — full news-gathering SOP, quality rules, and narration-length guidance.
- `references/configuration.md` — every config field explained, including optional 言序 publishing.
- `news.example.json` — annotated data schema with sample items.
- `config.example.json` — annotated configuration template.
