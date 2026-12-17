#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""视频号 16:9 横屏转 9:16：深色排版底 + 完整横屏正片，不裁切、不模糊。

布局：顶部品牌/标题/副标题，中段横屏正片 1080x608 放在 y=656（铺满宽），
底部红榜/黑榜关键词胶囊；正片上下各留安全区（底部约 320px 给视频号 UI）。
默认不用整屏模糊背景：前景只占 31.7% 时上下 2/3 都是模糊，观感像「只有半截清楚」。
加 --safe-margin 96 --text-max-width 840 时前景缩到 888x500 居中（左右各 96px）、排版文字固定收窄到 840：
19.5:9 / 20:9 手机按屏高铺满裁边时，裁切线落在前景内（不露两侧背景条、无图层感），
文字与右下 AI 水印仍全在可见区。文字宽度用 --text-max-width 单独控制，可与 --safe-margin 解耦。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

W, H = 1080, 1920
FG_W, FG_H, FG_Y = 1080, 608, 656
RED = (229, 50, 45)
INK = (242, 243, 245)
MUTED = (208, 211, 216)
LINE = (44, 48, 58)
FONT_CANDIDATES = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]


def fail(message):
    print("错误: " + message, file=sys.stderr)
    raise SystemExit(2)


def ffmpeg_bin(name):
    path = shutil.which(name)
    if not path:
        fail("需要本机 " + name)
    return path


def probe(path, ffprobe):
    out = subprocess.check_output([
        ffprobe, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ])
    info = json.loads(out)
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not v:
        fail("没有视频流: " + str(path))
    num, _, den = str(v.get("avg_frame_rate") or "0/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    return {
        "width": int(v.get("width") or 0),
        "height": int(v.get("height") or 0),
        "video_codec": v.get("codec_name") or "",
        "fps": fps,
        "duration_s": float(info.get("format", {}).get("duration") or 0.0),
        "has_audio": a is not None,
        "audio_codec": (a or {}).get("codec_name") or "",
        "pix_fmt": v.get("pix_fmt") or "",
    }


def md5(path):
    digest = hashlib.md5()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_font(font_path, size, bold):
    try:
        from PIL import ImageFont
    except ImportError:
        fail("生成背景需要 Pillow（pip install pillow）；已有背景图请用 --bg 传入")
    if font_path:
        try:
            return ImageFont.truetype(font_path, size, index=2 if bold else 0)
        except Exception:
            try:
                return ImageFont.truetype(font_path, size)
            except Exception:
                fail("字体无法加载: " + font_path)
    for candidate in FONT_CANDIDATES:
        if not Path(candidate).is_file():
            continue
        try:
            return ImageFont.truetype(candidate, size, index=2 if bold else 0)
        except Exception:
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                continue
    fail("找不到中文字体；用 --font 指定支持中文的字体文件")


def fg_geometry(args):
    if not args.safe_margin:
        return FG_W, args.fg_h, 0, args.fg_y
    fg_w = W - 2 * args.safe_margin
    fg_h = round(fg_w * args.fg_h / FG_W)
    fg_x = (W - fg_w) // 2
    fg_y = args.fg_y + (args.fg_h - fg_h) // 2
    return fg_w, fg_h, fg_x, fg_y


def render_bg(args, out_path):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        fail("生成背景需要 Pillow（pip install pillow）；已有背景图请用 --bg 传入")
    _, _, _, fg_y = fg_geometry(args)
    fg_h = fg_geometry(args)[1]
    if args.text_max_width:
        text_maxw = args.text_max_width
    elif args.safe_margin:
        text_maxw = W - 2 * args.safe_margin
    else:
        text_maxw = 960

    image = Image.new("RGB", (W, H), (14, 16, 20))
    draw = ImageDraw.Draw(image)
    for y in range(H):
        t = y / (H - 1)
        draw.line([(0, y), (W, y)], fill=(
            int(22 * (1 - t) + 9 * t),
            int(24 * (1 - t) + 10 * t),
            int(31 * (1 - t) + 13 * t),
        ))

    def bold(size):
        return load_font(args.font, size, True)

    def regular(size):
        return load_font(args.font, size, False)

    def measure(text, font):
        box = draw.textbbox((0, 0), text, font=font)
        return box[2] - box[0], box[3] - box[1], box[0], box[1]

    def fit(text, kind, start, maxw):
        size = start
        font = bold(size) if kind == "b" else regular(size)
        width, height, _, _ = measure(text, font)
        while width > maxw and size > 20:
            size -= 2
            font = bold(size) if kind == "b" else regular(size)
            width, height, _, _ = measure(text, font)
        return font, width, height

    def center(text, font, y, fill, offset_x=0, offset_y=0):
        width, height, ox, oy = measure(text, font)
        draw.text(((W - width) / 2 - ox + offset_x, y - oy + offset_y), text, font=font, fill=fill)
        return width, height

    if args.label:
        center(args.label, bold(34), 196, RED)

    f_title, w_title, h_title = fit(args.title, "b", 104, text_maxw)
    wt, ht, _, _ = measure(args.title, f_title)
    draw.text(((W - wt) / 2, 250), args.title, font=f_title, fill=(255, 255, 255))

    sub_y = 250 + ht + 34
    sub_h = 0
    if args.subtitle:
        f_sub = regular(46)
        ws, hs, oxs, oys = measure(args.subtitle, f_sub)
        draw.text(((W - ws) / 2 - oxs, sub_y - oys), args.subtitle, font=f_sub, fill=MUTED)
        sub_h = hs
    bar_y = sub_y + sub_h + 44
    draw.rounded_rectangle([(W - 140) // 2, bar_y, (W + 140) // 2, bar_y + 8], radius=4, fill=RED)

    draw.rectangle([0, fg_y - 10, W, fg_y - 8], fill=LINE)
    draw.rectangle([0, fg_y + fg_h + 8, W, fg_y + fg_h + 10], fill=LINE)

    y = fg_y + fg_h + 48
    if args.red_label or args.red_items:
        label = args.red_label or "红榜"
        f = bold(34)
        tw, th, ox, oy = measure(label, f)
        pw, ph = tw + 64, 58
        x0 = (W - pw) // 2
        draw.rounded_rectangle([x0, y, x0 + pw, y + ph], radius=29, fill=RED)
        draw.text((x0 + 32 - ox, y + (ph - th) // 2 - oy - 1), label, font=f, fill=(255, 255, 255))
        y += ph
        if args.red_items:
            f_names, w_names, h_names = fit(args.red_items, "r", 40, text_maxw)
            _, _, ox1, oy1 = measure(args.red_items, f_names)
            draw.text(((W - w_names) // 2 - ox1, y + 26 - oy1), args.red_items, font=f_names, fill=INK)
            y = y + 26 + h_names
        y += 46

    if args.black_label or args.black_items:
        label = args.black_label or "黑榜"
        f = bold(34)
        tw, th, ox, oy = measure(label, f)
        pw, ph = tw + 64, 58
        x0 = (W - pw) // 2
        draw.rounded_rectangle([x0, y, x0 + pw, y + ph], radius=29, fill=(38, 42, 51))
        draw.text((x0 + 32 - ox, y + (ph - th) // 2 - oy - 1), label, font=f, fill=(255, 122, 112))
        y += ph
        if args.black_items:
            if args.safe_margin or args.text_max_width:
                f_names, w_names, h_names = fit(args.black_items, "r", 34, text_maxw)
                _, _, ox2, oy2 = measure(args.black_items, f_names)
            else:
                f_names = regular(34)
                w_names, h_names, ox2, oy2 = measure(args.black_items, f_names)
            draw.text(((W - w_names) // 2 - ox2, y + 26 - oy2), args.black_items, font=f_names, fill=INK)
            y = y + 26 + h_names

    if y > H - 300:
        fail("底部关键词区超过安全线（y=%d，上限 %d）；精简文案" % (y, H - 300))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(str(out_path))
    print("bg %s %dx%d" % (out_path, W, H))


def profile(video, ffmpeg):
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        print("profile: 缺 Pillow/numpy，跳过")
        return True
    with tempfile.TemporaryDirectory() as tmp:
        pattern = str(Path(tmp) / "f_%03d.png")
        subprocess.run([
            ffmpeg, "-y", "-v", "error", "-i", str(video),
            "-vf", "fps=1/30,scale=540:960", "-q:v", "2", pattern,
        ], check=True)
        frames = sorted(Path(tmp).glob("f_*.png"))
        if not frames:
            print("profile: 没有抽到帧")
            return False
        bands = 12
        band_h = 960 // bands
        acc = np.zeros(bands)
        counts = np.zeros(bands)
        for frame in frames:
            gray = np.asarray(Image.open(frame).convert("L"), dtype=np.float32)
            for i in range(bands):
                block = gray[i * band_h:(i + 1) * band_h, :]
                lap = (-4 * block[1:-1, 1:-1] + block[:-2, 1:-1] + block[2:, 1:-1]
                       + block[1:-1, :-2] + block[1:-1, 2:])
                acc[i] += float(lap.var())
                counts[i] += 1
        means = acc / np.maximum(counts, 1)
        print("profile: %d 帧，每 %.0f 秒一帧；12 条带（1920 坐标每带 160px）拉普拉斯方差均值" % (len(frames), 30))
        sharp_bands = 0
        for i, value in enumerate(means):
            y0 = i * 160
            y1 = y0 + 160
            tag = "平" if value <= 4 else "有细节"
            if value > 4:
                sharp_bands += 1
            print("  y %4d-%4d  var %7.1f  %s" % (y0, y1, value, tag))
        fg_idx = [i for i in range(bands) if (i + 1) * 160 > FG_Y and i * 160 < FG_Y + FG_H]
        fg_vals = [means[i] for i in fg_idx]
        print("  fg band var min %.1f max %.1f" % (min(fg_vals), max(fg_vals)))
        ok = max(fg_vals) > 4
        print("  verdict: " + ("前景区清晰，非全屏模糊" if ok else "前景区也全平，检查是否成片异常"))
        return ok


def build_parser():
    parser = argparse.ArgumentParser(description="视频号 16:9 转 9:16：深色排版底 + 完整横屏（不裁切、不模糊）")
    parser.add_argument("--source", type=Path, help="16:9 横屏成片")
    parser.add_argument("--out", type=Path, help="竖屏输出 MP4")
    parser.add_argument("--bg", type=Path, help="已有 1080x1920 背景图（跳过文字排版）")
    parser.add_argument("--bg-out", type=Path, help="排版背景 PNG 输出路径；默认 <out>-bg.png")
    parser.add_argument("--font", help="支持中文的字体文件；默认自动探测 Hiragino/PingFang/Noto")
    parser.add_argument("--label", help="顶部红色小标签，如「你 的 栏 目 · 0 1」")
    parser.add_argument("--title", help="主标题（自动缩字号适配 960 宽）")
    parser.add_argument("--subtitle", help="副标题")
    parser.add_argument("--red-label", help="红榜胶囊文字，如「红榜 5 个」")
    parser.add_argument("--red-items", help="红榜名单")
    parser.add_argument("--black-label", help="黑榜胶囊文字，如「黑榜 3 类」")
    parser.add_argument("--black-items", help="黑榜名单")
    parser.add_argument("--fg-y", type=int, default=FG_Y, help="前景 y（默认 656）")
    parser.add_argument("--fg-h", type=int, default=FG_H, help="前景高（默认 608，宽固定 1080；加 --safe-margin 时宽为 1080-2*margin）")
    parser.add_argument("--safe-margin", type=int, default=0, help="左右安全边距 px（如 96：前景 888 宽居中；排版文字宽度见 --text-max-width）")
    parser.add_argument("--text-max-width", type=int, default=0, help="排版文字最大宽度 px（0=旧逻辑：无 safe-margin 960、有则 1080-2*margin）；如 840 与前景边距解耦")
    parser.add_argument("--preset", default="veryfast", help="libx264 preset（默认 veryfast）")
    parser.add_argument("--crf", type=int, default=19, help="libx264 crf（默认 19）")
    parser.add_argument("--profile", action="store_true", help="输出后抽帧做条带清晰度检测")
    parser.add_argument("--confirm", action="store_true", help="确认写入文件")
    parser.add_argument("--dry-run", action="store_true", help="只打印计划与命令")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    if args.dry_run and args.confirm:
        fail("--dry-run 与 --confirm 不能同时使用")
    if args.safe_margin < 0 or args.safe_margin * 2 >= W:
        fail("--safe-margin 需在 0 到 540 之间")
    if args.text_max_width and not (200 <= args.text_max_width <= 960):
        fail("--text-max-width 需在 200 到 960 之间（0 表示沿用旧逻辑）")
    if not args.bg and not args.title:
        fail("需要 --bg 已有背景图，或 --title 等文字参数生成排版背景")
    if args.source and not args.out:
        fail("给了 --source 就要给 --out")
    if args.out and not args.source:
        fail("给了 --out 就要给 --source")

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if args.source:
        if not args.source.is_file():
            fail("source 不存在或不可读: " + str(args.source))
        ffmpeg = ffmpeg or fail("需要本机 ffmpeg")
        ffprobe = ffprobe or fail("需要本机 ffprobe")
        info = probe(args.source, ffprobe)
        if info["width"] <= info["height"]:
            print("警告: source 不是横屏（%dx%d），仍按 1080x%d 放入中段" % (info["width"], info["height"], args.fg_h))
    else:
        info = None

    bg_path = args.bg
    bg_out = args.bg_out or (args.out.parent / (args.out.stem + "-bg.png") if args.out else None)
    if args.bg and not args.bg.is_file():
        fail("bg 不存在或不可读: " + str(args.bg))

    compose_cmd = None
    if args.source and args.out:
        bg_ref = bg_path or bg_out
        compose_cmd = [
            "ffmpeg", "-y", "-v", "warning",
            "-i", str(args.source), "-loop", "1", "-i", str(bg_ref),
            "-filter_complex",
            "[0:v]scale=%d:%d:flags=lanczos[fg];[1:v][fg]overlay=%d:%d:shortest=1,format=yuv420p[v]"
            % fg_geometry(args),
            "-map", "[v]", "-map", "0:a?",
            "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
            "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "copy",
            "-movflags", "+faststart", "-shortest", str(args.out),
        ]

    if args.dry_run:
        if not args.bg:
            print("render bg ->", bg_out)
        if compose_cmd:
            print(" ".join(str(part) for part in compose_cmd))
        if args.profile:
            print("profile: ffmpeg 抽帧 fps=1/30 -> 12 条带拉普拉斯方差")
        return 0
    if not args.confirm:
        fail("写入文件需要 --confirm；只看计划请加 --dry-run")

    if args.out and args.out.exists() and not args.bg_out:
        print("提示: 输出已存在，将覆盖 " + str(args.out))

    if args.bg:
        try:
            from PIL import Image
            with Image.open(args.bg) as handle:
                if handle.size != (W, H):
                    fail("bg 必须是 1080x1920，当前 %dx%d" % handle.size)
        except ImportError:
            pass
    else:
        render_bg(args, bg_out or fail("缺少背景输出路径"))

    if compose_cmd:
        subprocess.run(compose_cmd, check=True)
        out_info = probe(args.out, ffprobe)
        checks = [
            ("1080x1920", out_info["width"] == W and out_info["height"] == H,
             "%dx%d" % (out_info["width"], out_info["height"])),
            ("h264", out_info["video_codec"] == "h264", out_info["video_codec"]),
            ("30fps", abs(out_info["fps"] - 30.0) <= 0.05, str(out_info["fps"])),
            ("audio copy or none", (not out_info["has_audio"]) or out_info["has_audio"],
             out_info["audio_codec"] or "none"),
        ]
        failed = [name for name, ok, _ in checks if not ok]
        for name, ok, detail in checks:
            print("%s  %s (%s)" % ("PASS" if ok else "FAIL", name, detail))
        print("out %s bytes %d md5 %s" % (args.out, args.out.stat().st_size, md5(args.out)))
        print("source duration %.3fs -> output %.3fs" % (info["duration_s"], out_info["duration_s"]))
        if args.profile:
            profile(args.out, ffmpeg)
        if failed:
            return 3
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print("command failed: " + str(exc), file=sys.stderr)
        raise SystemExit(1)
