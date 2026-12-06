---
name: daily-ai-news
description: Generate a complete daily AI news digest from a single structured news.json — including a WeChat public-account article (Markdown + HTML), a vertical short-video (silent + dubbed versions), a cover image, and video-title/hashtag suggestions. Also turn an article/chapter-structured article.json into a vertical 视频号 video (silent + dubbed); use this when the user wants a video for an existing article or explainer rather than a news list. This skill should be used when the user says "生成每日AI新闻与视频号视频" (canonical trigger for the full news + 视频号 video pipeline), or asks to run a daily AI news task, produce an AI morning briefing, create a 公众号 AI 早报, generate a 视频号 news video, 把文章做成视频号视频, or batch-produce multi-format content from a list of news items; it also covers setup/onboarding questions (怎么配置 / 绑定公众号 / 连接言序 / how to set up or bind a WeChat account). When publish.enabled is true, pushing the article draft to WeChat via the 言序 (yanxu) connector is a required step (draft only, never broadcast), and both news-video MP4 files must be presented to the conversation. **Setup questions are read-only** — read docs/USAGE.md and answer from it; do NOT gather news, generate any deliverable, or push a draft.
agent_created: true
version: 1.1.0
---

# Daily AI News

## Purpose

Turn one structured `news.json` into a full set of daily-AI-news deliverables. All generation is data-driven: the same JSON produces the article, cover, video, and titles. No personal paths, account IDs, or font paths are hard-coded — everything lives in configuration.

## When to Use

- The user says "生成每日AI新闻与视频号视频" — the **canonical trigger** for the full pipeline (article + cover + both 视频号 MP4s + titles + draft push); or "执行每日AI新闻任务" / "生成今日AI早报" / "AI早报" / "run daily AI news".
- The user wants a 公众号 article + 视频号 video + cover generated together from a news list.
- The user wants to batch-produce multi-format content from structured news data.
- The user wants a 视频号 video for an **existing article or explainer** (not a news list) — e.g. "把这篇文章做成视频号视频" / "给文章配一条竖屏视频" / "generate an article video".
- The user asks a **setup / onboarding question** — how to install, connect the 言序 (yanxu) connector, bind a WeChat public account, obtain `account_id` / `theme_id`, or configure `publish`. **Documentation-only path:** read `docs/USAGE.md` and answer from it, then stop. Do **not** run Steps 2–7 — no news gathering, no generation, no draft push.

## Core Principle

**One `news.json` drives everything.** Gather and verify the news first, write it into `news.json`, then run the scripts. Never hard-code news content into scripts.

**Two data models, two renderers.** `news.json` (N news items) drives the daily digest; `article.json` (cover + N chapter pages + outro) drives an article video. Keep them separate — a chapter video has no news cards, and a news list has no chapters. Both share the same `Renderer`, fonts, palette and BGM from `gen_news_video.py` / `build_news_audio.py`.

## Workflow

### Step 1 — Prepare configuration (first run only)

Copy `config.example.json` to `config.json` and fill in personal values (output directory, brand name, fonts, optional publish account). Copy `news.example.json` to `news.json`. For an article video, copy `article.example.json` to `article.json` instead. See `references/configuration.md` for every field.

### Step 2 — Gather and verify news

Search the web for the day's AI news. Cross-verify each item with multiple sources. Produce **10 items** by default, each with: `no`, `category`, `title`, `points` (3), `source`, `narration` (spoken script for TTS), `body` (full article paragraph). Fill top-level fields (`date`, `weekday`, `date_tag`, `headline`, `abstract`, `lead`, `cover_keywords`, `closing`, `titles`, `hashtags`, etc.). Write the result to `news.json`. Read `references/workflow.md` for the full SOP and quality rules.

**Baseline + incremental replacement (default sourcing strategy).** Re-collecting all 10 items from scratch every day is wasteful and lets issues drift; re-publishing the sample unchanged misses the day's biggest stories. Use a **structural baseline** instead:

- **Baseline = the shape, not the news.** Treat `news.example.json` as the reference for the contract: 10 items, 3 points each, 45–70-char narrations, three title groups of 3. It fixes shape and pacing, not the news itself. Search and verify the day's news as above, then fit it into that shape — no script or config change is needed.
- **Incremental verification.** Still cross-verify every retained item (≥2 independent sources). Replace only items that are stale or clearly outweighed; do not re-rank the whole issue.
- **Replacement threshold.** Swap an item only if the candidate is reported by **≥3 independent sources** (one stricter than the ≥2 inclusion bar) **and** is relevant to the day's main thread. Keep item count, `points` count and narration length unchanged.
- Cost scales with the *delta*, not with all 10 items. List the actual sources in each `source` field so the decision stays auditable.

### Step 3 — Render article and titles

```bash
python scripts/render_article.py --data news.json --config config.json
```

Produces `<prefix><tag>_公众号文章.md`, `.html`, and `_标题标签.md` in the output directory. The HTML version is paste-ready for the WeChat editor.

### Step 4 — Generate cover and news video

```bash
python scripts/gen_news_cover.py --data news.json --config config.json
python scripts/gen_news_video.py --data news.json --config config.json
python scripts/build_news_audio.py --data news.json --config config.json
```

These produce the horizontal cover JPG, the silent vertical MP4, and the dubbed MP4. Scene count and duration scale automatically with the number of news items. Dubbed audio needs network access (edge-tts); the silent video and cover work fully offline.

**Deliver the videos.** Present **both** MP4 files (silent and dubbed) to the conversation after generation. They are user-facing deliverables, not merely files left in the output directory.

### Step 5 — Alternative: generate a video for an article

When the request is a video **for an existing article** rather than a daily digest, derive a chapter outline from the article's sections and write it into `article.json` (see `article.example.json`):

- Top level: `tag`, `eyebrow`, `title`, `subtitle`[], `cover_narration`, `closing` (`title`, `bullets`[], `slogan`, `narration`).
- `pages`[]: each with `tag`, `title` (use `\n` for line breaks, ≤3 lines), `bullets`[] (≤5), `narration`.

```bash
python scripts/gen_article_video.py --data article.json --config config.json
```

Produces `<tag>_文章视频号版.mp4` (silent) and `<tag>_文章视频号版_配音版.mp4`. **Scene durations are decided by the measured TTS length of each narration** — the voice is never sped up (`atempo` is not used). If edge-tts is unreachable, the script falls back to a silent video with estimated durations. Never hard-code article text into a script.

**Scope boundary (deliberate).** This step produces **only those two MP4 files**. It does **not** produce the 1175×500 horizontal cover JPG, the Markdown/HTML article, or the title/hashtag candidates — those belong to Step 4 (`gen_news_cover.py`) and Step 3 / Step 7 (`render_article.py`), and must not be folded into `gen_article_video.py`. The `draw_cover` scene is the video's first frame, not the cover image. Keep this boundary so every deliverable has exactly one source and each video type has one unambiguous trigger.

### Step 6 — Push article draft to WeChat (required when enabled)

**When `config.json` has `publish.enabled: true`, this step is REQUIRED — do not skip it.** Use the yanxu tools to push the draft to the configured account. This creates a **draft only**; never broadcast. Read `references/configuration.md` → "Publishing" for the exact tool sequence. If `publish.enabled` is false, skip — the Markdown/HTML article files are already complete deliverables.

### Step 7 — Output video titles and hashtags

Read `<prefix><tag>_标题标签.md` and present the title candidates (疑问钩子 / 干货速览 / 反差冲突) plus one recommended combination and the hashtags to the user. For an article video (Step 5), derive candidates in the same three tones from the article content instead.

## Dependencies

Install once: `pip install -r requirements.txt` (Pillow, imageio-ffmpeg, edge-tts). Fonts are auto-detected across Windows/macOS/Linux; override in config if detection fails.

## Resources

- `scripts/common.py` — shared config/data loading, validation, cross-platform font detection.
- `scripts/render_article.py` — Markdown + HTML article and title/hashtag rendering.
- `scripts/gen_news_cover.py` — horizontal cover image.
- `scripts/gen_news_video.py` — silent vertical news-card video + shared `Renderer`.
- `scripts/build_news_audio.py` — TTS + BGM dubbed news video; also provides `gen_bgm` / `get_duration`.
- `scripts/gen_article_video.py` — chapter-style article → vertical video (silent + dubbed), TTS-driven scene durations.
- `references/workflow.md` — full news-gathering SOP, quality rules, and article-video schema.
- `references/configuration.md` — every config field explained, including optional 言序 publishing.
- `docs/USAGE.md` — end-to-end setup guide for new users: install, connect the 言序 (yanxu) connector, bind a WeChat public account (admin QR scan), obtain `account_id` / `theme_id`, configure `publish`, run the first digest and the draft-push tool sequence, plus troubleshooting. **Consult this for any setup, connector-authorization or account-binding question.**
- `news.example.json` — annotated news data schema with sample items.
- `article.example.json` — annotated chapter-style data schema for article videos.
- `config.example.json` — annotated configuration template.
