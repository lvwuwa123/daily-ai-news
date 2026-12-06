# -*- coding: utf-8 -*-
"""生成竖版无声视频（新闻卡片逐条动画）。场景数、时长由 news.json 动态决定。

用法：
    python gen_news_video.py --data news.json --config config.json
"""
from __future__ import annotations

import argparse
import subprocess
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

from common import load_data, load_config, detect_fonts, resolve_out_dir, require_valid, add_common_args


def clamp(x): return max(0.0, min(1.0, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def appear(t, start, dur=0.6): return ease((t - start) / dur)


class Renderer:
    def __init__(self, cfg, W, H, FB, FR):
        self.W, self.H = W, H
        self.FB, self.FB_PATH = FB, FB
        self.FR = FR
        pal = cfg.get("palette") or {}
        self.BG = tuple(pal.get("bg", [8, 12, 24]))
        self.CYAN = tuple(pal.get("cyan", [0, 212, 255]))
        self.GOLD = tuple(pal.get("gold", [245, 197, 66]))
        self.WHITE = tuple(pal.get("white", [240, 244, 252]))
        self.GRAY = tuple(pal.get("gray", [150, 166, 192]))
        self.DIM = tuple(pal.get("dim", [70, 86, 112]))
        self._m = Image.new("L", (10, 10))
        self._md = ImageDraw.Draw(self._m)

    def font(self, sz, bold=True):
        return ImageFont.truetype(self.FB_PATH if bold else self.FR, sz)

    def fit_font(self, text, max_w, max_sz, bold=True, min_sz=18):
        sz = max_sz
        while sz > min_sz:
            f = self.font(sz, bold)
            if self._md.textlength(text, font=f) <= max_w:
                return f
            sz -= 2
        return self.font(min_sz, bold)

    def wrap(self, text, f, max_w):
        lines, cur = [], ""
        for ch in text:
            if cur and self._md.textlength(cur + ch, font=f) > max_w:
                lines.append(cur); cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        return lines

    def col(self, base, alpha):
        a = clamp(alpha)
        return tuple(int(self.BG[i] * (1 - a) + base[i] * a) for i in range(3))

    def typed(self, d, text, x, y, f, base, alpha, anchor=None):
        if alpha <= 0.01 or not text:
            return
        d.text((x, y), text, font=f, fill=self.col(base, alpha), anchor=anchor)

    def make_base(self, label=""):
        W, H = self.W, self.H
        im = Image.new("RGB", (W, H), self.BG)
        d = ImageDraw.Draw(im)
        for gx in range(60, W, 80):
            for gy in range(150, H, 80):
                d.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=(14, 20, 38))
        d.line([(90, 70), (W - 90, 70)], fill=(28, 40, 64), width=4)
        if label:
            d.text((W - 90, 240), label, font=self.font(280, True), fill=(16, 24, 42), anchor="ra")
        return im

    def draw_cover(self, d, lt, data, cfg):
        W = self.W
        self.typed(d, "AI · 每 日 早 报", 90, 520, self.font(30, False), self.DIM, appear(lt, 0.2))
        title = (cfg.get("brand") or {}).get("main_title", "每日AI早报")
        n = int(appear(lt, 0.4, 1.6) * len(title))
        self.typed(d, title[:n], W // 2, 700, self.font(96, True), self.WHITE, 1.0, "mm")
        date_line = data["date"] + (f" · {data['weekday']}" if data.get("weekday") else "")
        self.typed(d, date_line, W // 2, 860, self.font(56, True), self.CYAN, appear(lt, 1.6), "mm")
        self.typed(d, data.get("headline", "10件大事，一文速览"), W // 2, 1000,
                   self.font(38, False), self.GRAY, appear(lt, 2.3), "mm")

    def draw_hook(self, d, lt, data):
        W = self.W
        self.typed(d, f"{data['date']}的AI圈", W // 2, 720, self.font(64, True), self.WHITE, appear(lt, 0.3), "mm")
        self.typed(d, "发生了这些大事", W // 2, 880, self.font(64, True), self.WHITE, appear(lt, 1.0), "mm")
        self.typed(d, "看完你就跟上节奏了", W // 2, 1080, self.font(38, False), self.CYAN, appear(lt, 1.8), "mm")

    def draw_news(self, d, lt, item):
        W = self.W
        self.typed(d, "NEWS " + item["no"], 90, 220, self.font(36, True), self.CYAN, appear(lt, 0.3))
        cat = item["category"]
        cf = self.font(34, True)
        cw = int(self._md.textlength(cat, font=cf)) + 48
        ca = appear(lt, 0.5)
        d.rounded_rectangle([W - 90 - cw, 206, W - 90, 282], radius=22, fill=self.col((0, 74, 96), ca))
        self.typed(d, cat, W - 90 - cw + 24, 218, cf, self.GOLD, ca)
        title = item["title"]
        tf = self.fit_font(title, 900, 68, True)
        lines = self.wrap(title, tf, 900)
        shown = int(appear(lt, 0.6, 1.4) * len(title))
        cnt, y = 0, 340
        for ln in lines:
            take = max(0, min(len(ln), shown - cnt))
            if take > 0:
                self.typed(d, ln[:take], 90, y, tf, self.WHITE, 1.0)
            cnt += len(ln); y += int(tf.size * 1.3)
        py = y + 70
        for i, p in enumerate(item["points"]):
            pa = appear(lt, 2.0 + i * 0.7, 0.6)
            off = int((1 - pa) * 24)
            d.rectangle([92, py + 14 + off, 104, py + 26 + off], fill=self.col(self.GOLD, pa))
            self.typed(d, p, 128, py + off, self.fit_font(p, 880, 40, False), self.WHITE, pa)
            py += 122
        self.typed(d, item["source"], 90, 1720, self.fit_font(item["source"], 900, 28, False),
                   self.GRAY, appear(lt, 5.0))

    def draw_end(self, d, lt, data):
        W = self.W
        closing = data.get("closing_screen") or {}
        self.typed(d, closing.get("q", "你最关注哪一条？"), W // 2, 720, self.font(60, True), self.WHITE, appear(lt, 0.4), "mm")
        self.typed(d, closing.get("a", "评论区聊聊"), W // 2, 880, self.font(72, True), self.CYAN, appear(lt, 1.2), "mm")
        self.typed(d, closing.get("sub", "关注我，每天带你读懂AI"), W // 2, 1080,
                   self.font(36, False), self.GRAY, appear(lt, 2.6), "mm")


def build_video(data, cfg, out_dir) -> str:
    vcfg = cfg.get("video") or {}
    W, H = int(vcfg.get("width", 1080)), int(vcfg.get("height", 1920))
    FPS = int(vcfg.get("fps", 20))
    cover_s = int(vcfg.get("cover_seconds", 4))
    hook_s = int(vcfg.get("hook_seconds", 4))
    news_s = int(vcfg.get("news_seconds", 8))
    end_s = int(vcfg.get("end_seconds", 8))

    news = data["news"]
    FB, FR = detect_fonts(cfg)
    r = Renderer(cfg, W, H, FB, FR)

    # 场景序列：封面 + 钩子 + N条新闻 + 结尾
    labels = ["", ""] + [n["no"] for n in news] + [""]
    durations = [cover_s, hook_s] + [news_s] * len(news) + [end_s]
    starts, s = [], 0
    for du in durations:
        starts.append(s); s += du
    TOTAL = s

    bases = [r.make_base(labels[i]) for i in range(len(durations))]
    BLACK = Image.new("RGB", (W, H), (0, 0, 0))

    tag = data.get("date_tag") or data.get("date_iso") or "video"
    prefix = (cfg.get("brand") or {}).get("output_prefix", "每日AI早报")
    OUT = out_dir / f"{prefix}{tag}_视频号版.mp4"

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    total_frames = TOTAL * FPS
    frame = 0
    for idx, du in enumerate(durations):
        for k in range(du * FPS):
            lt = k / FPS
            gp = (starts[idx] + lt) / TOTAL
            im = bases[idx].copy()
            d = ImageDraw.Draw(im)
            d.line([(90, 70), (90 + int((W - 180) * gp), 70)], fill=r.CYAN, width=4)
            if idx == 0:
                r.draw_cover(d, lt, data, cfg)
            elif idx == 1:
                r.draw_hook(d, lt, data)
            elif idx <= len(news) + 1:
                r.draw_news(d, lt, news[idx - 2])
            else:
                r.draw_end(d, lt, data)
            sa = min(appear(lt, 0, 0.45), appear(du - lt, 0, 0.45))
            if sa < 0.999:
                im = Image.blend(BLACK, im, sa)
            proc.stdin.write(im.tobytes())
            frame += 1
            if frame % 400 == 0:
                print("frame", frame, "/", total_frames, flush=True)

    proc.stdin.close()
    ret = proc.wait()
    print("TOTAL", TOTAL, "s | frames", frame, "| rc", ret)
    return str(OUT)


def main() -> None:
    ap = argparse.ArgumentParser(description="生成无声竖版视频")
    add_common_args(ap)
    args = ap.parse_args()
    data = load_data(args.data); require_valid(data)
    cfg = load_config(args.config)
    out_dir = resolve_out_dir(cfg, args.out)
    path = build_video(data, cfg, out_dir)
    print("VIDEO", path)


if __name__ == "__main__":
    main()
