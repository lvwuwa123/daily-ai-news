# -*- coding: utf-8 -*-
"""把章节式文章（article.json）渲染成竖屏视频号视频（无声版 + 配音版）。

与 gen_news_video.py 的区别：新闻视频先定场景时长、再把口播调速塞进窗口；
本脚本先合成口播、按实测长度决定场景时长，人声无需变速。两者共用同一套
Renderer / 字体 / 配色 / BGM，只是数据模型与时长决定权不同。

用法：
    python gen_article_video.py --data article.json --config config.json --out ./output
"""
from __future__ import annotations

import argparse
import asyncio
import math
import subprocess
import sys
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    add_common_args, detect_fonts, load_article_data, load_config,
    require_valid_article, resolve_out_dir,
)
from gen_news_video import Renderer, appear  # noqa: E402
from build_news_audio import gen_bgm, get_duration  # noqa: E402


# 场景结构：(kind, tag, title, bullets, narration, extra)
def build_scenes(data):
    scenes = [(
        "cover", "", data["title"], data.get("subtitle") or [],
        data.get("cover_narration") or data["title"].replace("\n", ""),
        {"eyebrow": data.get("eyebrow", "")},
    )]
    for i, p in enumerate(data["pages"]):
        scenes.append((
            "section", p["tag"], p["title"], p["bullets"], p["narration"],
            {"label": f"{i + 1:02d}"},
        ))
    closing = data.get("closing") or {}
    scenes.append((
        "end", "", closing.get("title", "感谢观看"), closing.get("bullets") or [],
        closing.get("narration") or "以上就是本期内容，欢迎关注。",
        {"slogan": closing.get("slogan", "")},
    ))
    return scenes


def draw_cover(r, d, lt, s, W):
    _, _, title, bullets, _, extra = s
    eyebrow = extra.get("eyebrow", "")
    if eyebrow:
        r.typed(d, eyebrow, W // 2, 560, r.font(34, False), r.DIM, appear(lt, 0.2), "mm")
    for i, ln in enumerate(title.split("\n")):
        r.typed(d, ln, W // 2, 760 + i * 130, r.fit_font(ln, 900, 92, True),
                r.WHITE, appear(lt, 0.5 + i * 0.4), "mm")
    for i, b in enumerate(bullets):
        r.typed(d, b, W // 2, 1130 + i * 90, r.fit_font(b, 900, 44, False),
                r.CYAN, appear(lt, 1.6 + i * 0.5), "mm")


def draw_section(r, d, lt, s):
    _, tag, title, bullets, _, _ = s
    r.typed(d, tag, 90, 300, r.font(34, True), r.CYAN, appear(lt, 0.2))
    y = 480
    for i, ln in enumerate(title.split("\n")):
        r.typed(d, ln, 90, y, r.fit_font(ln, 900, 84, True),
                r.WHITE, appear(lt, 0.4 + i * 0.35))
        y += 140
    y += 100
    # 要点行距自适应：页面数可变，保证最后一条仍落在视频号安全区内
    step = min(150, max(85, (1480 - y) // max(1, len(bullets))))
    for i, b in enumerate(bullets):
        a = appear(lt, 1.4 + i * 0.7, 0.6)
        off = int((1 - a) * 24)
        yy = y + i * step
        d.rectangle([92, yy + 22 + off, 106, yy + 36 + off], fill=r.col(r.GOLD, a))
        r.typed(d, b, 132, yy + off, r.fit_font(b, 850, 46, False), r.WHITE, a)


def draw_end(r, d, lt, s, W):
    _, _, title, bullets, _, extra = s
    r.typed(d, title, W // 2, 680, r.fit_font(title, 900, 110, True),
            r.WHITE, appear(lt, 0.3), "mm")
    for i, b in enumerate(bullets):
        base = r.CYAN if i == 0 else r.GRAY
        r.typed(d, b, W // 2, 900 + i * 100, r.fit_font(b, 900, 44, False),
                base, appear(lt, 1.0 + i * 0.5), "mm")
    slogan = extra.get("slogan", "")
    if slogan:
        r.typed(d, slogan, W // 2, 1240, r.fit_font(slogan, 900, 40, False),
                r.GOLD, appear(lt, 2.4), "mm")


def cleanup(work):
    for f in work.glob("*"):
        f.unlink()
    work.rmdir()


def main() -> None:
    ap = argparse.ArgumentParser(description="把 article.json 渲染成竖屏视频号视频（无声+配音）")
    add_common_args(ap)
    args = ap.parse_args()

    data = load_article_data(args.data)
    require_valid_article(data)
    cfg = load_config(args.config)
    out_dir = resolve_out_dir(cfg, args.out)

    vcfg = cfg.get("video") or {}
    W, H = int(vcfg.get("width", 1080)), int(vcfg.get("height", 1920))
    FPS = int(vcfg.get("fps", 20))
    avcfg = cfg.get("article_video") or {}
    MIN_S = int(avcfg.get("min_scene_seconds", 4))
    PAD = float(avcfg.get("narration_padding", 1.0))
    acfg = cfg.get("audio") or {}
    VOICE = acfg.get("voice", "zh-CN-XiaoxiaoNeural")
    RATE = acfg.get("rate", "+10%")
    VOICE_VOL = float(acfg.get("voice_volume", 1.0))
    BGM_VOL = float(acfg.get("bgm_volume", 0.12))

    scenes = build_scenes(data)
    tag = data.get("tag") or "article"
    silent = out_dir / f"{tag}_文章视频号版.mp4"
    final = out_dir / f"{tag}_文章视频号版_配音版.mp4"
    work = out_dir / f"_article_video_work_{tag}"
    work.mkdir(exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    # 1) 先合成口播，按实测长度决定场景时长；TTS 不可用时降级为无声版
    async def tts():
        for i, s in enumerate(scenes):
            await edge_tts.Communicate(s[4], VOICE, rate=RATE).save(str(work / f"v{i:02d}.mp3"))
            print("tts", i, "done", flush=True)

    dubbed = True
    try:
        asyncio.run(tts())
        measured = [get_duration(ffmpeg, str(work / f"v{i:02d}.mp3"))
                    for i in range(len(scenes))]
        durations = [max(MIN_S, math.ceil(d + PAD)) for d in measured]
    except Exception as e:
        print(f"[warn] 口播合成失败，只生成无声版：{e}", file=sys.stderr)
        dubbed = False
        # 中文 TTS 约 5.8 字/秒，按字数估算场景时长
        durations = [max(MIN_S, math.ceil(len(s[4]) / 5.8 + PAD)) for s in scenes]

    starts, total = [], 0
    for du in durations:
        starts.append(total)
        total += du
    print("SCENES", durations, "TOTAL", total, flush=True)

    # 2) 渲染无声视频（复用新闻视频的 Renderer，视觉完全一致）
    FB, FR = detect_fonts(cfg)
    r = Renderer(cfg, W, H, FB, FR)
    bases = [r.make_base(s[5].get("label", "")) for s in scenes]
    BLACK = Image.new("RGB", (W, H), (0, 0, 0))
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(silent)],
        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for idx, du in enumerate(durations):
        for k in range(du * FPS):
            lt = k / FPS
            gp = (starts[idx] + lt) / total
            im = bases[idx].copy()
            d = ImageDraw.Draw(im)
            d.line([(90, 70), (90 + int((W - 180) * gp), 70)], fill=r.CYAN, width=4)
            kind = scenes[idx][0]
            if kind == "cover":
                draw_cover(r, d, lt, scenes[idx], W)
            elif kind == "section":
                draw_section(r, d, lt, scenes[idx])
            else:
                draw_end(r, d, lt, scenes[idx], W)
            sa = min(appear(lt, 0, 0.45), appear(du - lt, 0, 0.45))
            if sa < 0.999:
                im = Image.blend(BLACK, im, sa)
            proc.stdin.write(im.tobytes())
    proc.stdin.close()
    proc.wait()
    print("SILENT", silent)

    if not dubbed:
        cleanup(work)
        return

    # 3) 人声按场景窗口对齐（时长已按口播定，无需 atempo 变速）+ BGM + 合成
    clips = []
    for i, du in enumerate(durations):
        clip = work / f"c{i:02d}.wav"
        af = (f"apad,atrim=0:{du},afade=t=in:st=0:d=0.08,"
              f"afade=t=out:st={du - 0.2}:d=0.2,asetpts=PTS-STARTPTS")
        subprocess.run([ffmpeg, "-y", "-i", str(work / f"v{i:02d}.mp3"), "-af", af,
                        "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(clip)],
                       capture_output=True)
        clips.append(clip)
    concat = work / "concat.txt"
    concat.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
    voice, bgm = work / "voice.wav", work / "bgm.wav"
    subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-c:a", "pcm_s16le", str(voice)], capture_output=True)
    gen_bgm(str(bgm), total)
    fc = (f"[1:a]volume={VOICE_VOL}[v];[2:a]volume={BGM_VOL},atrim=0:{total}[b];"
          f"[v][b]amix=inputs=2:normalize=0,aresample=44100[a]")
    res = subprocess.run(
        [ffmpeg, "-y", "-i", str(silent), "-i", str(voice), "-i", str(bgm),
         "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", str(final)],
        capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr[-1200:], file=sys.stderr)

    cleanup(work)
    print("FINAL", final, get_duration(ffmpeg, str(final)), "s")


if __name__ == "__main__":
    main()
