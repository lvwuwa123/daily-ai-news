# News Gathering Workflow (SOP)

This reference describes how to produce a high-quality `news.json`. It is the intellectual core of the skill — the scripts only render what this step collects.

## 1. Gathering

- Use web search with a freshness filter (last 1–2 days) for "AI news / 大模型 / 人工智能 / 最新发布".
- Run multiple searches from different angles: model releases, funding, policy, chips, research, industry.
- Target **10 items** (configurable). Each item must be **cross-verified by ≥2 independent sources** before inclusion.
- Avoid repeating items from the previous day's digest. If the user runs the task twice in one day, confirm before regenerating.

### Baseline + incremental replacement (default)

Rebuilding all 10 items from scratch on every run is wasteful and lets issues drift; re-publishing the sample unchanged misses the day's biggest stories. Use a **structural baseline** — the baseline is a *contract*, not a set of news items:

- `news.example.json` is the reference for the contract: **10 items, 3 points each, 45–70-char narrations, three title groups**. It fixes shape and pacing, not the news itself — every retained item still needs §1-level verification, so a long-running daily task does not conflict with "avoid repeating the previous day's digest".
- Search the day's news as above, then fit the verified items into that shape. Replace only items that are stale or clearly outweighed; keep the rest after re-verification. Do not re-rank the whole issue.
- **Replacement bar:** a candidate must be reported by **≥3 independent sources** (stricter than the ≥2 inclusion bar in §1) **and** be relevant to the day's main thread. Keep item count, `points` count and narration length unchanged so no script or config edit is needed.
- Record the actual sources in `source` (already required by §2) so the choice stays auditable.

Cost scales with the *delta*, not with all 10 items; the fixed contract keeps issues consistent across a month of daily runs.

## 2. Item Schema — field by field

| Field | Type | Rules |
| --- | --- | --- |
| `no` | string | Two-digit sequence: "01", "02", ... |
| `category` | string | Short tag, 3–5 chars: 国产开源 / 资本动向 / 大厂产品 / 安全治理 / 芯片算力 / 科研突破 / 具身智能 ... |
| `title` | string | Short headline, ≤16 Chinese chars. Used on the **video card** only. Keep it punchy. |
| `flash_title` | string | **Article only (recommended).** 36氪式「标题即事实」完整陈述句, ~20–35 chars, e.g. "OpenAI凌晨发布GPT-6.3，首次原生理解音视频、可自主工作24小时". Used as the article's 速览条 and per-item heading. Falls back to `title` when absent — but always supply it so the article reads like a news flash, not a label. |
| `points` | string[] | Exactly **3** short bullet points, each ≤18 chars, the "so what" of the item. Video card + fallback only. |
| `source` | string | "来源：A / B" — list the verified sources. Rendered as "（A / B）" in the article. |
| `narration` | string | Spoken TTS script for this item. See length guidance below. |
| `body` | string | Full article paragraph, 100–200 chars, keeps a newsroom tone, ends with a insight sentence. |
| `comment` / `highlights` | legacy | 傅盛式字段（犀利点评 / 数据卡片）。快讯式文章**不渲染**，可留在数据中供视频/历史版本使用。 |

## 3. Narration Length Guidance (important)

The dubbed video gives each news item a fixed time window (`video.news_seconds`, default 8s). edge-tts speaks Chinese at roughly **5.5–6 chars/second** at `rate=+10%`. To keep the voice natural (atempo < 1.8):

- Keep each `narration` around **45–70 Chinese chars**.
- Lead with "第N，" then the core fact + one number + one takeaway.
- Cut filler words, English acronyms spelled out, and long clauses. If a narration is too long, the audio script speeds it up — audible as rushed speech.

Example (good):
```
第一，OpenAI连发六篇论文，宣称证伪四维光滑庞加莱猜想，两条数学路线构造奇异四维球面，还附四十五万行Lean证明，尚待独立验证。
```

Example (too long — will sound rushed):
```
第一，OpenAI在公开数学仓库一口气发布了六篇论文，宣称证伪了悬置半个多世纪的光滑四维庞加莱猜想，论文作者栏只有OpenAI一个名字，用Khovanov同调和非阿贝尔单极子两条独立路线构造出了奇异四维球面，还推导出无穷多个反例。
```

## 4. Top-level Fields

| Field | Purpose |
| --- | --- |
| `date` | e.g. "12月6日" — used in video cover, hook, narration. |
| `weekday` | e.g. "星期日" — appended to cover date. |
| `date_tag` | e.g. "12.6" — part of output filenames. |
| `date_iso` | e.g. "2026-12-06" — fallback filename tag / cover tag. |
| `headline` | e.g. "10件大事，一文速览" — cover subtitle + narration intro. |
| `digest_headline` | **Article only.** 串烧主标题 for the 9点1氪-style article (e.g. "GPT-6.3首秀、英伟达改收租、Meta造出读心解码器"). Falls back to the part of `abstract` before "……". |
| `author` | **Article only.** "整理丨" 署名 (defaults to `brand.author`, then "爪哇手记"). |
| `abstract` | One-sentence summary — used as WeChat draft abstract and as `digest_headline` fallback. |
| `lead` / `one_liner` / `slogan` / `signoff` | Legacy 傅盛-style fields. Kept in data for backward-compat but **not rendered** in the 快讯式 article. |
| `column_name` | Optional override for the article header brand title (defaults to `brand.main_title` in config). |
| `cover_keywords` | 4 keywords on the cover bottom-right, separated by " · ". |
| `closing` | Article "写在最后" section. |
| `closing_narration` | Spoken outro (defaults to a standard line if omitted). |
| `closing_screen` | `{q, a, sub}` for the final video card. |
| `disclaimer` | Usually "本文信息来自公开新闻渠道交叉验证…不构成投资建议。" |
| `titles` | Object with three arrays: 疑问钩子型 / 干货速览型 / 反差冲突型. |
| `recommended` | One recommended title + cover subtitle combination. |
| `hashtags` | Space-separated hashtags string. |

## 4b. Article Layout Format (36氪《9点1氪》快讯式)

`render_article.py` renders the 公众号 article in a clean, news-flash layout modeled on 36氪's 《9点1氪》. Shape:

```
每日AI早报：GPT-6.3首秀、英伟达改收租、Meta造出读心解码器…  ← column + digest_headline
2026年12月12日 星期六　｜　整理丨爪哇手记                    ← date_line + author

---
今日要闻                                                    ← 编号速览列表
01 GPT-6.3首发　02 英伟达只租不卖　…　10 美收紧密码学研究    ← 每条 no + title
---

01 OpenAI发GPT-6.3                                          ← 编号 + title（加粗）
正文段落（body）……
（财联社 / IT之家 / ChatHome）                              ← source 去「来源：」前缀，括号包裹

…… × 10

本文信息来自公开新闻渠道交叉验证……                          ← disclaimer（无 END 落款）
```

Rules:
- **串烧主标题** `digest_headline`: 3–5 个当日最重磅看点，用顿号/逗号串起，不写「10件大事一文速览」这类套话（那是视频标题，不是文章主标题）。缺省时从 `abstract` 的「……」前段自动提取。
- **整理署名** `author`: data 或 `config.brand.author`，默认「爪哇手记」。
- **今日要闻** 速览列表: 直接由 10 条 `no` + `title` 生成，无需额外字段。
- **每条正文** 只有三段：加粗编号标题 → `body` → `（来源）`。**不渲染** `category` / `highlights` / `comment` / `one_liner` / `signoff`——这些字段可留在数据里（视频与历史版本仍可能用），但快讯式文章不展示。
- **来源**: 写作「来源：A / B」，渲染时自动去掉「来源：」并用中文括号包裹为「（A / B）」。
- Light theme, near-black text, minimal dividers for clean WeChat rendering; the dark neon palette stays for cover/video only.
- All new fields are optional and fall back gracefully, so older `news.json` files still render in the new style.

## 5. Video Title Craft

Produce candidates in three tones (3 each):

- **疑问钩子型** — a surprising question that demands an answer.
- **干货速览型** — date + "N件大事" + what's covered.
- **反差冲突型** — juxtapose two opposing facts from the day's news.

The recommended combination should pair an 反差冲突 main title (grabs attention) with a 干货速览 cover subtitle (reassures and drives completion).

## 6. Quality Checklist

- [ ] 10 items, each cross-verified.
- [ ] Baseline strategy applied: retained items re-verified; every replacement met the ≥3-source threshold.
- [ ] No items repeated from the previous day.
- [ ] All 3 points per item are distinct and factual.
- [ ] Every item has a `flash_title` written as a complete factual sentence (标题即事实), ~20–35 chars.
- [ ] Every narration is 45–70 chars.
- [ ] Numbers/dates in narration match the article body.
- [ ] Titles include all three tone groups and a recommendation.
- [ ] `date`, `date_tag`, `date_iso` all refer to the same day.

## Appendix — Article videos (article.json)

Article videos use a **separate** data file and renderer. There is no news-gathering step: derive the chapter outline from an existing article instead. See `article.example.json` for a complete example.

### Schema

| Field | Type | Rules |
| --- | --- | --- |
| `tag` | string | Output filename tag, e.g. `"skill-intro"`. |
| `eyebrow` | string | Small line above the cover title. |
| `title` | string | Cover title; `\n` for line breaks (≤3 lines). |
| `subtitle` | string[] | Cover bullet lines. |
| `cover_narration` | string | Spoken script for the cover scene. |
| `pages` | object[] | Chapter pages, one per article section. |
| `pages[].tag` | string | e.g. `"PART 01"` — small cyan label. |
| `pages[].title` | string | `\n` for line breaks, ≤3 lines. |
| `pages[].bullets` | string[] | 1–5 short points; line spacing auto-adapts to the count. |
| `pages[].narration` | string | Spoken script for this page. |
| `closing` | object | `{title, bullets[], slogan, narration}` for the outro. |

### Narration length

Unlike news items, article narrations have **no fixed window** — the scene grows to fit the voice. Still keep each around **40–90 Chinese chars** so the video stays watchable. Long narrations make long scenes; very short ones hit `article_video.min_scene_seconds`.

### Rendering order

`gen_article_video.py` synthesizes TTS first, measures each clip, then renders the silent video and mixes voice + BGM. It produces both `<tag>_文章视频号版.mp4` and `<tag>_文章视频号版_配音版.mp4` in one run.
