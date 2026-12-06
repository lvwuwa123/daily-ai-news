# Daily AI News · 每日 AI 早报生成器

> 一份 `news.json`，一键生成公众号文章 + 封面图 + 视频号视频（无声/配音）+ 推荐标题话题标签。
>
> 也可以把任意文章写成 `article.json`，生成对应的竖屏视频号视频（章节式，无声/配音）。
>
> 一个 [WorkBuddy](https://workbuddy.tencent.com/) Skill，也可作为独立 Python 工具使用。
>
> GitHub 仓库：[github.com/lvwuwa123/daily-ai-news](https://github.com/lvwuwa123/daily-ai-news) · 作者 lvwuwa123

把每天搜集 AI 新闻、写稿、做封面、剪视频、想标题这套重复流程，抽象成**数据驱动**的一条流水线：你只负责产出结构化的数据，剩下的排版、绘图、配音、合成全部自动完成。

## 能生成什么

| 产物 | 说明 | 联网 |
| --- | --- | --- |
| 公众号文章 | Markdown 纯文本版 + HTML 内联排版版（可直接粘贴） | 否 |
| 封面图 | 1175×500 横版，深蓝紫霓虹风格 | 否 |
| 视频号视频 · 新闻卡片式（无声） | 1080×1920 竖版，逐条新闻动画 | 否 |
| 视频号视频 · 新闻卡片式（配音） | 上面加 TTS 人声 + 程序化轻音乐 | 是（edge-tts） |
| 视频号视频 · 文章章节式（无声+配音） | 给任意文章配竖屏视频：封面 + N 章节 + 结尾 | 配音版是 |
| 标题与话题标签 | 疑问钩子/干货速览/反差冲突三组候选 + 推荐组合 | 否 |

早报默认 10 条新闻、约 96 秒。**条数、时长、配色、字体、品牌名、输出目录全部可配置**。文章视频的时长则由每段口播的实际长度决定。

> **能力边界（有意设计）**：文章章节式视频只产出「无声 + 配音」两条 MP4，**不产出** 1175×500 横版封面图、Markdown/HTML 文章、标题与话题标签。这三项仍由 `news.json` 流水线中的 `gen_news_cover.py` 和 `render_article.py` 负责，不要合并进 `gen_article_video.py`。视频里的「封面页」是第一帧画面，不是那张横版封面 JPG。保持这个边界，每类产物才有唯一来源、每种视频才有唯一触发语。

## 核心设计

```
   news.json（新闻式：N 条新闻）        article.json（文章式：封面 + N 章节 + 结尾）
          │                                    │
   ┌──────┼────────┬──────────┐                │
   ▼      ▼        ▼          ▼                ▼
 文章    封面   新闻卡片视频  配音合成      章节式视频（无声 + 配音）
MD/HTML   JPG   gen_news_video  build_audio   gen_article_video
   │                 固定时长 → 人声调速      口播实测 → 决定场景时长
 标题标签MD
```

两套数据模型**并列、不合并**：新闻卡片和章节页的内容结构不同，强行统一必然有一方被削足适履。但两者共用同一个 `Renderer`、字体、配色与 BGM，所以看起来是同一个品牌。

- **零硬编码**：没有写死的个人公众号 ID、路径或字体路径。个人配置全在 `config.json`（已 gitignore）。
- **跨平台**：字体在 Windows 微软雅黑 / macOS PingFang / Linux DejaVu-Noto 之间自动探测。
- **推送开关**：`config.json` 里 `publish.enabled: true` 且连接了言序（yanxu）时，每次执行都会把文章草稿推进公众号（只建草稿、不群发）；关闭或未连接则跳过，不影响本地产物。

## 快速开始

> 第一次上手（连接言序、绑定自己的公众号、拿 `account_id`、推送草稿）请看 [完整使用指南](docs/USAGE.md)。

### 作为 WorkBuddy Skill 使用

把整个目录放到 `~/.workbuddy/skills/daily-ai-news/`，然后直接对 WorkBuddy 说：

> 执行每日 AI 新闻任务

Skill 会引导联网抓新闻、写 `news.json`、跑完全套脚本；`publish.enabled: true` 时**必做**推草稿到公众号（只建草稿、不群发），并把无声版 + 配音版两条 MP4 **直接输出到对话**供查看下载，最后输出标题与话题标签。

要给**已有文章**配视频，说：

> 把这篇文章做成视频号视频

Skill 会从文章提炼章节结构写入 `article.json`，再跑 `gen_article_video.py`。

### 作为独立 Python 工具使用

```bash
# 1. 依赖
pip install -r requirements.txt

# 2. 配置（只需一次）
cp config.example.json config.json
cp news.example.json news.json      # 然后编辑成当天的新闻

# 3. 一键生成早报（在 skill 目录下执行）
python scripts/render_article.py
python scripts/gen_news_cover.py
python scripts/gen_news_video.py
python scripts/build_news_audio.py

# 4. 或者：给一篇文章做视频（用 article.json，一步出无声+配音两版）
cp article.example.json article.json   # 然后编辑成你的文章结构
python scripts/gen_article_video.py

# 产物默认在 ./output/
```

所有脚本都支持三个可选参数：

```bash
python scripts/gen_news_video.py \
  --data /path/to/news.json \
  --config /path/to/config.json \
  --out /path/to/output
```

不传则默认读取 skill 目录下的 `news.json` / `config.json`，输出到配置里的 `output_dir`。

## 数据结构

`news.json` 是唯一数据源。顶层是日期、标题、封面关键词、导语、结尾、标题候选等；`news` 数组里每条新闻包含：

```json
{
  "no": "01",
  "category": "科研突破",
  "title": "标题（≤16字）",
  "points": ["要点1", "要点2", "要点3"],
  "source": "来源：A / B",
  "narration": "口播词（45-70字，配音用）",
  "body": "公众号正文段落（100-200字）"
}
```

完整注释示例见 [`news.example.json`](news.example.json)，字段规则见 [`references/workflow.md`](references/workflow.md)。

**文章视频走另一份数据**：`article.json` 顶层放 `tag` / `eyebrow` / `title` / `subtitle` / `cover_narration` / `closing`，`pages[]` 里每页是 `{tag, title, bullets, narration}`。它不从公众号 HTML 自动解析，而是文章的结构化提纲——由你（或 Agent）从文章章节提炼。完整示例见 [`article.example.json`](article.example.json)，字段规则见 [`references/workflow.md`](references/workflow.md) 的 Appendix。

## 目录结构

```
daily-ai-news/
├── SKILL.md                    # WorkBuddy skill 定义（触发条件 + 工作流）
├── README.md
├── LICENSE                     # MIT
├── requirements.txt
├── config.example.json         # 配置模板（复制为 config.json）
├── news.example.json           # 新闻式数据示例（复制为 news.json）
├── article.example.json        # 文章式数据示例（复制为 article.json）
├── scripts/
│   ├── common.py               # 公共：配置/数据加载、校验、字体探测
│   ├── render_article.py       # 文章 MD/HTML + 标题标签
│   ├── gen_news_cover.py       # 封面图
│   ├── gen_news_video.py       # 无声新闻视频 + 共用 Renderer
│   ├── build_news_audio.py     # 新闻视频配音合成（含 gen_bgm）
│   └── gen_article_video.py    # 文章 → 竖屏视频（无声 + 配音）
└── references/
    ├── workflow.md             # 新闻搜集 SOP、质量规范、文章视频 schema
    └── configuration.md        # 配置项详解 + 言序推送说明
```

## 配置要点

只需改 `config.json` 里少数几项：

- `output_dir` — 产物放哪。
- `brand.main_title` / `output_prefix` — 你的栏目名与文件名前缀。
- `fonts` — 自动探测失败时手动指定字体路径。
- `video.*_seconds` — 新闻视频各场景时长（改条数后总时长自动变）。
- `article_video.min_scene_seconds` / `narration_padding` — 文章视频的时长下限与口播后留白；场景时长本身由口播实测决定。
- `publish` — 可选，启用言序推送时填公众号 ID（**切勿提交到 Git**）。

完整字段说明见 [`references/configuration.md`](references/configuration.md)。

## FAQ

**Q: 一定要联网吗？**
封面、文章、无声视频完全离线。新闻视频的配音版需要联网（edge-tts 是微软免费 TTS），文章视频配音失败时会自动降级为无声版。BGM 是本地程序生成的，无需音频素材。

**Q: 不是 10 条可以吗？**
可以。条数由 `news.json` 里 `news` 数组长度决定，视频场景数和总时长自动跟着变，口播也逐条对应。3 条、20 条都能跑。

**Q: 能给任意文章做视频吗？**
能。把文章拆成封面 + 若干章节 + 结尾写进 `article.json`，跑 `gen_article_video.py` 一步出无声版和配音版。注意它不是从 HTML 自动解析，而是你提供结构化提纲；每章的 `narration` 决定该章时长，人声不加速。

**Q: 两种视频有什么区别？**
新闻卡片式：固定场景时长，人声调速塞进窗口（`atempo`）。文章章节式：先测口播时长、再据此定场景时长，人声原速。前者适合 N 条短讯，后者适合一篇有结构的文章。

**Q: 字体报错怎么办？**
脚本会跨平台自动找中文字体。若在特殊系统上探测失败，在 `config.json` 的 `fonts` 里填你机器上任意 `.ttf`/`.ttc` 中文字体的绝对路径。

**Q: 能改配色/版式吗？**
能。配色在 `config.json` 的 `palette`，封面尺寸在 `cover`，都在脚本里等比适配。改完重新跑即可。

**Q: 言序推送是什么？**
言序是 WorkBuddy 生态里发布微信公众号文章的连接器。启用后能把文章自动存进公众号草稿箱（不是群发）。开源用户没连也没关系，本地 Markdown/HTML 文章是完整可用的产物。

**Q: 新闻从哪来？**
数据本身不内置抓取逻辑——WorkBuddy Skill 模式会让 Agent 联网搜集并交叉验证后写入 `news.json`。独立工具模式下由你自己填。这样设计是为了让数据来源可替换、可审计。

## License

[MIT](LICENSE) — 自由使用、修改、商用，保留版权声明即可。

新闻内容版权归原始来源所有；本项目仅提供排版与自动化工具，不转载原文立场。
