# Daily AI News · 每日 AI 早报生成器

> 一份 `news.json`，一键生成公众号文章 + 封面图 + 视频号视频（无声/配音）+ 推荐标题话题标签。
>
> 一个 [WorkBuddy](https://workbuddy.tencent.com/) Skill，也可作为独立 Python 工具使用。
>
> GitHub 仓库：[github.com/lvwuwa123/daily-ai-news](https://github.com/lvwuwa123/daily-ai-news) · 作者 lvwuwa123

把每天搜集 AI 新闻、写稿、做封面、剪视频、想标题这套重复流程，抽象成**数据驱动**的一条流水线：你只负责产出结构化的新闻数据，剩下的排版、绘图、配音、合成全部自动完成。

## 能生成什么

| 产物 | 说明 | 联网 |
| --- | --- | --- |
| 公众号文章 | Markdown 纯文本版 + HTML 内联排版版（可直接粘贴） | 否 |
| 封面图 | 1175×500 横版，深蓝紫霓虹风格 | 否 |
| 视频号视频（无声） | 1080×1920 竖版，逐条新闻动画 | 否 |
| 视频号视频（配音） | 上面加 TTS 人声 + 程序化轻音乐 | 是（edge-tts） |
| 标题与话题标签 | 疑问钩子/干货速览/反差冲突三组候选 + 推荐组合 | 否 |

默认 10 条新闻、约 96 秒。**条数、时长、配色、字体、品牌名、输出目录全部可配置**，条数变化时视频时长自动缩放。

## 核心设计

```
             news.json（唯一数据源）
                    │
     ┌──────────────┼──────────────┬─────────────┐
     ▼              ▼              ▼             ▼
 render_article  gen_cover    gen_video    build_audio
     │              │              │             │
  文章MD/HTML    封面JPG       无声MP4        配音MP4
     │
  标题标签MD
```

- **零硬编码**：没有写死的个人公众号 ID、路径或字体路径。个人配置全在 `config.json`（已 gitignore）。
- **跨平台**：字体在 Windows 微软雅黑 / macOS PingFang / Linux DejaVu-Noto 之间自动探测。
- **可选推送**：如果在 WorkBuddy 里连接了言序（yanxu）连接器，可把文章草稿自动推到公众号；没有也不影响本地产出。

## 快速开始

### 作为 WorkBuddy Skill 使用

把整个目录放到 `~/.workbuddy/skills/daily-ai-news/`，然后直接对 WorkBuddy 说：

> 执行每日 AI 新闻任务

Skill 会引导联网抓新闻、写 `news.json`、跑完全套脚本、可选推送草稿、输出标题标签。

### 作为独立 Python 工具使用

```bash
# 1. 依赖
pip install -r requirements.txt

# 2. 配置（只需一次）
cp config.example.json config.json
cp news.example.json news.json      # 然后编辑成当天的新闻

# 3. 一键生成（在 skill 目录下执行）
python scripts/render_article.py
python scripts/gen_news_cover.py
python scripts/gen_news_video.py
python scripts/build_news_audio.py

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

## 目录结构

```
daily-ai-news/
├── SKILL.md                    # WorkBuddy skill 定义（触发条件 + 工作流）
├── README.md
├── LICENSE                     # MIT
├── requirements.txt
├── config.example.json         # 配置模板（复制为 config.json）
├── news.example.json           # 带注释的数据示例（复制为 news.json）
├── scripts/
│   ├── common.py               # 公共：配置/数据加载、校验、字体探测
│   ├── render_article.py       # 文章 MD/HTML + 标题标签
│   ├── gen_news_cover.py       # 封面图
│   ├── gen_news_video.py       # 无声视频
│   └── build_news_audio.py     # 配音合成
└── references/
    ├── workflow.md             # 新闻搜集 SOP 与质量规范
    └── configuration.md        # 配置项详解 + 言序推送说明
```

## 配置要点

只需改 `config.json` 里少数几项：

- `output_dir` — 产物放哪。
- `brand.main_title` / `output_prefix` — 你的栏目名与文件名前缀。
- `fonts` — 自动探测失败时手动指定字体路径。
- `video.*_seconds` — 各场景时长（改条数后总时长自动变）。
- `publish` — 可选，启用言序推送时填公众号 ID（**切勿提交到 Git**）。

完整字段说明见 [`references/configuration.md`](references/configuration.md)。

## FAQ

**Q: 一定要联网吗？**
封面、文章、无声视频完全离线。只有配音版需要联网（edge-tts 是微软免费 TTS）。BGM 是本地程序生成的，无需音频素材。

**Q: 不是 10 条可以吗？**
可以。条数由 `news.json` 里 `news` 数组长度决定，视频场景数和总时长自动跟着变，口播也逐条对应。3 条、20 条都能跑。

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
