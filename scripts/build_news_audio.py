# -*- coding: utf-8 -*-
"""为无声视频合成配音（edge-tts 联网 TTS + 程序化轻音乐 BGM）。

口播文案来自 news.json 每条的 narration 字段，场景时长与 gen_news_video.py 一致。
用法：
    python build_news_audio.py --data news.json --config config.json
"""
from __future__ import annotations

import argparse
import asyncio
import math
import os
import re
import struct
import subprocess
import wave

import edge_tts
import imageio_ffmpeg

from common import load_data, load_config, resolve_out_dir, require_valid, add_common_args


def get_duration(ffmpeg, path):
    r = subprocess.run([ffmpeg, "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def run(ffmpeg, cmd, label):
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(label, "rc", r.returncode, flush=True)
    if r.returncode != 0:
        print(r.stderr[-1200:], flush=True)
    return r.returncode


def add_tone(buf, sin, sr, start_t, freq, dur, amp, fadein, fadeout):
    start = int(start_t * sr); n = int(dur * sr)
    step = freq * len(sin) / sr; pos = 0.0
    fi = max(1, int(fadein * sr)); fo = max(1, int(fadeout * sr))
    for j in range(n):
        idx = start + j
        if idx >= len(buf):
            break
        if j < fi: env = j / fi
        elif j > n - fo: env = max(0.0, (n - j) / fo)
        else: env = 1.0
        buf[idx] += amp * env * sin[int(pos) % len(sin)]
        pos += step


def gen_bgm(path, total):
    sr, n = 22050, 4096
    sin = [math.sin(2 * math.pi * i / n) for i in range(n)]
    buf = [0.0] * int(total * sr)
    chords = [
        [261.63, 329.63, 392.00, 493.88],
        [220.00, 261.63, 329.63, 392.00],
        [174.61, 220.00, 261.63, 329.63],
        [196.00, 246.94, 293.66, 392.00],
    ]
    clen = 4.0
    for ci in range(int(total / clen) + 1):
        ch = chords[ci % 4]; t0 = ci * clen
        for f in ch[:3]:
            add_tone(buf, sin, sr, t0, f, clen + 0.15, 0.055, 0.5, 0.9)
        for k in range(8):
            add_tone(buf, sin, sr, t0 + k * 0.5, ch[k % 4] * 2, 0.55, 0.045, 0.01, 0.35)
    peak = max(abs(x) for x in buf) or 1.0
    scale = 0.5 / peak
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        frames = bytearray()
        for x in buf:
            frames += struct.pack("<h", int(max(-1.0, min(1.0, x * scale)) * 32767))
        w.writeframes(bytes(frames))


def build_audio(data, cfg, out_dir) -> str:
    acfg = cfg.get("audio") or {}
    vcfg = cfg.get("video") or {}
    VOICE = acfg.get("voice", "zh-CN-XiaoxiaoNeural")
    RATE = acfg.get("rate", "+10%")
    VOICE_VOL = float(acfg.get("voice_volume", 1.0))
    BGM_VOL = float(acfg.get("bgm_volume", 0.12))

    cover_s = int(vcfg.get("cover_seconds", 4))
    hook_s = int(vcfg.get("hook_seconds", 4))
    news_s = int(vcfg.get("news_seconds", 8))
    end_s = int(vcfg.get("end_seconds", 8))
    news = data["news"]

    # 场景与口播一一对应
    segments = [
        (0, cover_s, f"{data['date']}AI早报，{data.get('headline', '10件大事，一文速览')}。"),
        (cover_s, hook_s, f"{data['date']}的AI圈，发生了这些大事，看完你就跟上节奏。"),
    ]
    cursor = cover_s + hook_s
    for item in news:
        segments.append((cursor, news_s, item["narration"]))
        cursor += news_s
    closing = data.get("closing_narration") or "你最关注哪一条？评论区聊聊。关注我，每天带你读懂AI。"
    segments.append((cursor, end_s, closing))
    TOTAL = cursor + end_s

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    tag = data.get("date_tag") or data.get("date_iso") or "video"
    prefix = (cfg.get("brand") or {}).get("output_prefix", "每日AI早报")
    VIDEO = out_dir / f"{prefix}{tag}_视频号版.mp4"
    OUT = out_dir / f"{prefix}{tag}_视频号版_配音版.mp4"
    if not VIDEO.exists():
        raise FileNotFoundError(f"找不到无声视频，请先运行 gen_news_video.py：{VIDEO}")

    work = out_dir / "_audio_work"
    work.mkdir(exist_ok=True)

    # 1) TTS
    async def gen_tts():
        for i, (_, _, text) in enumerate(segments):
            path = work / f"voice_{i:02d}.mp3"
            c = edge_tts.Communicate(text, VOICE, rate=RATE)
            await c.save(str(path))
            print("tts", i, "done", flush=True)
    asyncio.run(gen_tts())

    # 2) 各段调速裁切到场景窗口
    clips = []
    for i, (start, dur, _) in enumerate(segments):
        vp = work / f"voice_{i:02d}.mp3"
        tts_dur = get_duration(ffmpeg, str(vp))
        win = dur - 0.5
        atempo = tts_dur / win if tts_dur > win else 1.0
        atempo = min(2.2, max(0.5, atempo))
        clip = work / f"clip_{i:02d}.wav"
        af = (f"atempo={atempo:.4f},apad,atrim=0:{dur},"
              f"afade=t=in:st=0:d=0.08,afade=t=out:st={dur-0.2}:d=0.2,asetpts=PTS-STARTPTS")
        run(ffmpeg, [ffmpeg, "-y", "-i", str(vp), "-af", af, "-ar", "44100", "-ac", "1",
                     "-c:a", "pcm_s16le", str(clip)], f"clip{i}")
        clips.append(clip)

    # 3) 拼接人声
    concat_list = work / "concat.txt"
    concat_list.write_text("".join(f"file '{c}'\n" for c in clips), encoding="utf-8")
    voice_full = work / "voice_full.wav"
    run(ffmpeg, [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                 "-c:a", "pcm_s16le", str(voice_full)], "concat")

    # 4) BGM + 合成
    bgm = work / "bgm.wav"
    gen_bgm(str(bgm), TOTAL)
    fc = (f"[1:a]volume={VOICE_VOL}[v];[2:a]volume={BGM_VOL},atrim=0:{TOTAL}[b];"
          f"[v][b]amix=inputs=2:normalize=0,aresample=44100[a]")
    run(ffmpeg, [ffmpeg, "-y", "-i", str(VIDEO), "-i", str(voice_full), "-i", str(bgm),
                 "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", str(OUT)], "final")

    # 清理中间产物，保留成品
    for f in work.glob("*"):
        f.unlink()
    work.rmdir()
    print("FINAL", OUT, os.path.getsize(OUT) // 1024, "KB", "dur", get_duration(ffmpeg, str(OUT)), "s")
    return str(OUT)


def main() -> None:
    ap = argparse.ArgumentParser(description="合成配音版视频")
    add_common_args(ap)
    args = ap.parse_args()
    data = load_data(args.data); require_valid(data)
    cfg = load_config(args.config)
    out_dir = resolve_out_dir(cfg, args.out)
    path = build_audio(data, cfg, out_dir)
    print("AUDIO", path)


if __name__ == "__main__":
    main()
