# Daily AI News · 使用指南（从零到推送公众号草稿）

> 面向第一次拿到这个开源 Skill 的使用者：从安装、连接言序、绑定自己的公众号，到跑出第一期早报并把文章推进草稿箱。
>
> 仓库：[github.com/lvwuwa123/daily-ai-news](https://github.com/lvwuwa123/daily-ai-news) · MIT
>
> 返回 [README](../README.md)。下文提到的 `scripts/`、`references/`、`config.json` 等路径均相对**仓库根目录**。

---

## 0. 先分清三件事：谁干什么

很多人第一步就搞错，以为「装个东西就能让 AI 直接发公众号」。实际是三方分工：

| 角色 | 负责 | 不负责 |
| --- | --- | --- |
| **WorkBuddy + 本 Skill** | 抓新闻、写 `news.json`、生成文章 / 封面 / 视频 / 标题标签、调用言序工具 | 不直接连公众号后台 |
| **言序（yanxu）连接器** | 排版、建稿、把文章推进公众号**草稿箱** | 不群发、不替你审内容 |
| **微信公众平台后台** | 预览、修改、最终点「群发」 | — |

一句话记：**助手写稿，言序排版，后台群发。**

还有两个概念必须分开，这是最常见的坑：

- **连接（Connector）** 解决「WorkBuddy 能不能调用言序」；
- **绑定（公众号授权）** 解决「草稿往哪个号里投」。

只连不绑，发布时会报「未绑定公众号，请先添加公众号」，重新授权连接器也没用——绑定要单独做一次，且必须由**公众号管理员**扫码。

---

## 1. 安装 Skill

### 1.1 放到用户级 skills 目录

把整个仓库目录放到：

```
Windows : C:\Users\<你的用户名>\.workbuddy\skills\daily-ai-news\
macOS   : ~/.workbuddy/skills/daily-ai-news/
Linux   : ~/.workbuddy/skills/daily-ai-news/
```

WorkBuddy 靠目录里的 `SKILL.md` 自动加载，**不需要在技能市场里安装**（市场里那个同名的「每日AI新闻简报」是别人的通用模板，不是这个）。

> 若 `git clone` 不通（代理拦截 CONNECT 隧道时常见），可下载仓库 zip 解压到上述路径，效果一样。

### 1.2 装依赖

```bash
pip install -r requirements.txt
```

三个依赖：`Pillow`（画封面和视频帧）、`imageio-ffmpeg`（编码 MP4）、`edge-tts`（配音）。字体由脚本按系统自动探测（Windows 微软雅黑 / macOS PingFang / Linux DejaVu-Noto）。

### 1.3 初始化配置（只需一次）

```bash
cp config.example.json config.json
cp news.example.json   news.json       # 早报数据
cp article.example.json article.json  # 可选：文章视频数据
```

`config.json` / `news.json` / `article.json` 都已在 `.gitignore` 里，属于个人数据，**不会进 Git**。

---

## 2. 连接「言序」连接器（WorkBuddy 侧）

1. 打开 WorkBuddy 左侧栏的 **「专家 · 技能 · 连接器」**，切到 **「连接器」** 标签。
2. 在右上角搜索框输入 **「言序」**（注意：是在「连接器」标签下搜，不是「技能」标签）。
3. 找到言序卡片，点「+」或卡片本身，弹出连接面板。
4. 首次连接会跳到言序的 **OAuth 授权页**：用邮箱收 6 位验证码登录言序账号（没注册过会自动建号），勾选同意协议，核对「客户端 = WorkBuddy / 权限 = MCP」，点 **允许授权**。
5. 回到连接器列表，看到言序处于 **已连接 / 开启** 状态即可。凭据由 WorkBuddy 托管并自动续期，不用自己保存。

> 授权页域名可能是 `toolsvip.cn/authorize`，工作台是 `yanxuvip.cn`，属同一服务，以连接器实际弹出的页面为准。

**报错处理**

| 现象 | 处理 |
| --- | --- |
| 搜不到言序 | 确认在「连接器」标签下搜，不是「技能」 |
| 卡片没有「+」 | 说明之前连过，点开就是连接面板，不用重装 |
| 401 / 授权失效 | 打开连接面板重新走一次连接，**不要解绑重装** |

---

## 3. 在言序工作台绑定自己的公众号（关键一步）

连接只解决调用权限，这一步才把你的号接进来。

1. 浏览器打开言序工作台（`yanxuvip.cn`），用邮箱 + 6 位验证码登录。
2. 左侧栏 **「基础设置」→「微信公众号」→「新增账号」**。
3. 弹框点 **「去授权」**，跳到微信授权页。
4. **用这个公众号管理员的微信扫码**，手机上点确认。
5. 回到言序，弹框会自动带回 AppID 和公众号名称，点 **保存**；列表状态显示 **「已授权」** 即成功。

**几个要点**

- 扫码的微信必须是**管理员微信号**，随便一个微信号不行。
- **不用**自己去微信开发者平台抄 AppID / AppSecret，也**不用**配 API IP 白名单——言序服务端已经处理好了。这是走言序而不是直连的主要好处。
- 一个公众号尽量只绑一个言序账号；反复绑会覆盖凭证，之后发布会报错。
- 可选：在同一页给公众号设一个**默认排版主题**。不设也能发，但每次发布都得显式指定 `theme_id`（见下一节）。

---

## 4. 拿到两个 ID，写进 `config.json`

### 4.1 查询

在 WorkBuddy 里直接说「查一下我绑定的公众号和可用主题」，Agent 会调用两个只读工具。真实返回长这样（已脱敏）：

```json
// list_wechat_accounts
{"list": [{"name": "<你的公众号名>", "account_id": "<一长串数字>", "default_theme_id": null}]}

// list_theme_styles
{"list": [
  {"theme_id": "neon",      "name": "霓虹脉冲", "description": "适合 AI、大模型、前沿科技与算力话题"},
  {"theme_id": "terminal",  "name": "终端矩阵", "description": "适合技术拆解、代码、开发者向内容"},
  {"theme_id": "blackgold", "name": "曜金质感", "description": "适合高端深度稿、品牌与行业观察"},
  {"theme_id": "magma",     "name": "赤焰警示", "description": "适合热点评论、争议快评"},
  {"theme_id": "cobalt",    "name": "电光靛蓝", "description": "适合财报解读、行业数据"},
  {"theme_id": "violet",    "name": "紫电深空", "description": "适合概念产品、发布会内容"}
]}
```

**两个最容易写错的地方**

1. `account_id` **不是**公众号后台的 AppID，是言序返回的外部 ID。工具返回的账号名字段叫 `name`；`config.json` 里的 `account_name` 只是给人看的备注，填公众号显示名即可。
2. 如果 `default_theme_id` 是 `null`（很多账号默认如此），`publish_article` **必须显式传 `theme_id`**，否则发布走不下去。在 `config.json` 里写死一个是省事的做法。

### 4.2 配置

编辑 `config.json` 的 `publish` 段：

```json
"publish": {
  "enabled": true,
  "account_id": "<从 list_wechat_accounts 复制>",
  "account_name": "<你的公众号名>",
  "theme_id": "neon"
}
```

| 字段 | 说明 |
| --- | --- |
| `enabled` | `false` = 只出本地产物；`true` = 每次执行**必做**推草稿（只建草稿、不群发） |
| `account_id` | 必填，言序外部 ID |
| `account_name` | 备注，仅供自己辨认 |
| `theme_id` | 排版主题 ID，如 `neon`；账号无默认主题时必填 |

> **不要往 `config.json` 里写 `cover_img`。** 它是 `compose_article` 的运行时参数，由「上传封面 → 拿公网直链」这一步产生，不是配置项。
>
> **安全提醒**：`config.json` 含账号 ID，已被 `.gitignore` 排除。不要提交到 Git、不要贴进公开截图或 README。

其余可改字段（`output_dir`、`brand`、`video.*_seconds`、`audio.voice`、`palette` 等）见 `references/configuration.md`。默认值已覆盖：1175×500 封面、1080×1920 / 20fps 视频、晓晓配音、10 条约 96 秒。

---

## 5. 跑第一期

### 5.1 Skill 模式（推荐）

对 WorkBuddy 说：

> 执行每日 AI 新闻任务

Skill 会按 `SKILL.md` 走完：联网搜集并交叉验证 10 条新闻 → 写 `news.json` → 渲染文章/封面/视频 → 推草稿 → 把无声版 + 配音版两条 MP4 输出到对话 → 给出三组标题候选与话题标签。

要给**已有文章**配竖屏视频，说：

> 把这篇文章做成视频号视频

它会把文章提炼成章节写入 `article.json`，再跑 `gen_article_video.py`。注意这是**另一套数据模型**，只产两条 MP4，不产封面图和标题标签。

### 5.2 独立 Python 工具模式

```bash
python scripts/render_article.py       # 文章 MD/HTML + 标题标签
python scripts/gen_news_cover.py       # 1175×500 封面 JPG
python scripts/gen_news_video.py       # 无声视频
python scripts/build_news_audio.py     # 配音视频（需联网 edge-tts）
```

所有脚本支持 `--data` / `--config` / `--out` 三个可选参数，不传则读 skill 目录下的 `news.json` / `config.json`。产物默认在 `./output/`。

### 5.3 推送链路内部做了什么

理解这六步，出问题时才知道该查哪一环：

| 步 | 工具 | 要点 |
| --- | --- | --- |
| 1 | `list_wechat_accounts` | 确认 `account_id`，顺便看 `default_theme_id` |
| 2 | `list_theme_styles` | 确认 `theme_id` 存在（如 `neon` = 霓虹脉冲） |
| 3 | `get_upload_channel` | 传 `{"scene":"cover"}` 拿一次性上传票据，**5 分钟内有效** |
| 4 | `curl -F "file=@<封面.jpg>" "<upload_url>"` | 换公网直链，作为 `cover_img` |
| 5 | `compose_article` | 传 `title`(≤30字) / `abstract`(≤100字) / `cover_img` / `blocks`，返回 `info_id` |
| 6 | `publish_article` | 传 `info_id` + `account_id` + `theme_id`，成功返回 `status=1` |

`blocks` 是扁平数组：`lead/heading/paragraph/quote` 的内容放 `content`，`image/list/table/code/end` 的内容放 `data`。本 Skill 直接用 `render_article.py` 的 `build_blocks()` 输出，不用手工拼。

**建稿 ≠ 发布**：第 5 步只是把文章存进言序，第 6 步才推进公众号草稿箱。两步分开，是为了给你一个反悔的机会。想先看稿可以说「先建稿，别发」。

**只到草稿箱，不会群发**。去公众号后台预览、修改，确认无误后手动点发送。

---

## 6. 常见问题速查

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 发布报「未绑定公众号」 | 只连了连接器、没在言序绑号 | 去言序工作台用**管理员微信**扫码绑定；重新授权连接器无效 |
| 每次都要手选主题 | 账号 `default_theme_id` 为空 | 在言序设默认主题，或在 `config.json` 写死 `theme_id` |
| `list_wechat_accounts` 返回空列表 | 绑定未完成 / 绑到了别的言序账号 | 回工作台确认状态是「已授权」，且登录的是同一个言序账号 |
| 搜不到言序连接器 | 在「技能」标签搜了 | 切到「连接器」标签 |
| 401 / 授权失效 | 凭据过期 | 重新走一次连接，不用解绑重装 |
| 草稿箱里找不到文章 | 只建了稿，或异步发布未完成 | 先查草稿箱，再查言序发布记录；正文图 >2 张会 `async=true`，稍后核对 `status` |
| 封面传不上去 | 超过 2MB | 压图；正文单图上限 1MB |
| 标题 / 摘要被拒 | 超过 30 / 100 字 | 缩短 |
| 视频没有配音 | edge-tts 联网失败 | 无声版照常产出；文章视频会自动降级为无声版 |
| 字体报错 | 特殊系统探测失败 | 在 `config.json` 的 `fonts` 填本机中文字体绝对路径 |
| `config.json` 被提交 | 含账号 ID | 确认 `.gitignore` 生效，立即从历史中移除并轮换 |

---

## 7. 不连言序也能用

把 `publish.enabled` 设为 `false`（或整个删掉 `publish` 段）即可。文章 Markdown + HTML 内联排版版本来就是可直接粘贴进公众号后台编辑器的完整产物，封面、视频、标题标签也全部照常生成。言序只是**省掉手动粘贴**这一步，不是前置依赖。

---

## 附：目录与文档索引

```
daily-ai-news/
├── SKILL.md                  # 触发条件 + 完整工作流（Step 1–7）
├── README.md                 # 能力清单、两种视频、FAQ
├── config.example.json       # 配置模板 → 复制为 config.json
├── news.example.json         # 新闻式数据示例 → 复制为 news.json
├── article.example.json      # 文章式数据示例 → 复制为 article.json
├── scripts/                  # 6 个脚本（文章/封面/两种视频/配音/公共）
└── references/
    ├── workflow.md           # 新闻搜集 SOP、字段规范、基线+增量替换策略
    └── configuration.md      # 全部配置字段 + 言序推送六步工具序列
```

---

**说明**：本文第 2、3 节的连接器授权与扫码绑定步骤整理自公开的实测教程，界面文案可能随版本变化，以实际页面为准；第 4、5 节的工具参数、返回结构与限制（标题 ≤30 字、封面 ≤2MB、草稿不群发、`default_theme_id` 为空需显式主题等）均由本 Skill 实际调用验证。
