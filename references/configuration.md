# Configuration Reference

`config.json` controls all output behavior. Copy `config.example.json` and edit. Every field has a sensible default — only a few need personalization.

## Fields

### Output & brand

| Field | Default | Meaning |
| --- | --- | --- |
| `output_dir` | `"./output"` | Where all deliverables are written. Relative paths resolve from the current working directory. |
| `brand.main_title` | `"每日AI早报"` | Big title on the video cover and cover image. |
| `brand.eyebrow` | `"DAILY AI BRIEF"` | Small uppercase line above the cover title. |
| `brand.output_prefix` | `"每日AI早报"` | Prefix for all output filenames. |

### Fonts

| Field | Default | Meaning |
| --- | --- | --- |
| `fonts.bold` | `"auto"` | Path to a bold CJK font. `"auto"` detects by OS (Windows 微软雅黑 / macOS PingFang / Linux DejaVu-Noto). |
| `fonts.regular` | `"auto"` | Path to a regular CJK font. |

Set explicit paths only if auto-detection fails on an unusual system.

### Palette (RGB arrays)

`bg`, `cyan`, `gold`, `white`, `gray`, `dim`, `dot` — the dark neon theme. Change these to rebrand the visuals. `cover` and `video` share the same palette for consistency.

### Cover

| Field | Default | Meaning |
| --- | --- | --- |
| `cover.width` / `cover.height` | `1175` / `500` | Horizontal WeChat cover size (≈2.35:1). Layout auto-scales with width. |

### Video

| Field | Default | Meaning |
| --- | --- | --- |
| `video.width` / `video.height` | `1080` / `1920` | Vertical 9:16 canvas. |
| `video.fps` | `20` | Frame rate. |
| `video.cover_seconds` | `4` | Cover scene duration. |
| `video.hook_seconds` | `4` | Hook scene duration. |
| `video.news_seconds` | `8` | Duration per news item. |
| `video.end_seconds` | `8` | Outro scene duration. |

Total duration = cover + hook + (news count × news_seconds) + end. With defaults and 10 items: 4+4+80+8 = **96s**. The audio script reads the same values, so video and voice stay in sync — the voice is sped up (`atempo`) to fit each fixed window.

### Article video

| Field | Default | Meaning |
| --- | --- | --- |
| `article_video.min_scene_seconds` | `4` | Lower bound for any scene. |
| `article_video.narration_padding` | `1.0` | Silence (seconds) appended after each narration before the scene ends. |

These apply **only** to `gen_article_video.py`. Its scene durations are **not** configured: each is computed as `max(min_scene_seconds, ceil(measured TTS duration + narration_padding))`. The voice is never sped up. `video.width` / `height` / `fps` and all `audio.*` fields are shared with the news video.

If edge-tts is unreachable, `gen_article_video.py` estimates durations from character count (~5.8 Chinese chars/sec) and produces only the silent video.

### Audio

| Field | Default | Meaning |
| --- | --- | --- |
| `audio.voice` | `"zh-CN-XiaoxiaoNeural"` | edge-tts voice name. |
| `audio.rate` | `"+10%"` | Speech rate. |
| `audio.voice_volume` | `1.0` | Voice level in the final mix. |
| `audio.bgm_volume` | `0.12` | Programmatic BGM level. |

## Publishing (required when enabled)

Pushing the article draft to a WeChat public account requires the **言序 (yanxu)** connector, which is WorkBuddy-specific. When `publish.enabled` is `false`, skip this step — the Markdown/HTML article files are already complete deliverables. **When `publish.enabled: true`, pushing the draft is a REQUIRED step** (see `SKILL.md` Step 6): do not skip it.

```json
"publish": {
  "enabled": false,
  "account_id": "",
  "account_name": "",
  "theme_id": "neon",
  "cover_img": ""
}
```

When `enabled: true` and the connector is available, use this tool sequence:

1. `mcp__yanxu__list_wechat_accounts` — confirm `account_id`.
2. `mcp__yanxu__list_theme_styles` — confirm `theme_id` (e.g. `neon` = 霓虹脉冲).
3. `mcp__yanxu__get_upload_channel` with `{"scene":"cover"}` — get an upload ticket.
4. Upload the cover JPG via `curl -F "file=@<cover>" "<upload_url>"` to get a public URL.
5. `mcp__yanxu__compose_article` — pass `title`, `abstract`, `cover_img`, and `blocks`. Build `blocks` from `render_article.py`'s `build_blocks()` output, or follow the block types in `news.example.json`.
6. `mcp__yanxu__publish_article` with `info_id`, `account_id`, `theme_id`.

Publishing creates a **draft**, never a mass send. Deleting/modifying in the account backend is always possible. Never hard-code `account_id` into scripts or commit it to Git — keep it in the local (gitignored) `config.json`.

## Offline behavior

- Cover, article rendering and silent news video: fully offline.
- Dubbed news video: needs network for edge-tts synthesis; BGM is generated locally.
- `gen_article_video.py`: the dubbed version needs edge-tts; if it is unreachable, the script still produces the silent video with estimated scene durations.
