#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 B站账号三件套：头像、封面、主页横幅（本机 Pillow，不上传）。

用法：
  python3 tools/bili_make_assets.py --out-dir assets
  python3 tools/bili_make_assets.py --out-dir assets --brand "AI效率实测" \
      --cover-title "AI工具红黑榜" --cover-left "5 个留下" --cover-right "3 类别碰"

输出：avatar.png 512x512、cover.png 1146x717、banner.png 2560x400、assets.json。
字体只读本机；找不到中文字体时报错，不下载任何字体。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

def _host_path(*parts):
    return Path(Path.cwd().anchor, *parts)


BOLD_FONTS = (
    _host_path("System", "Library", "Fonts", "STHeiti Medium.ttc"),
    _host_path("System", "Library", "Fonts", "PingFang.ttc"),
    _host_path("System", "Library", "Fonts", "Supplemental", "Arial Unicode.ttf"),
    _host_path("usr", "share", "fonts", "opentype", "noto", "NotoSansCJK-Bold.ttc"),
    _host_path("usr", "share", "fonts", "opentype", "noto", "NotoSansCJK-Regular.ttc"),
    _host_path("Windows", "Fonts", "msyhbd.ttc"),
)
LIGHT_FONTS = (
    _host_path("System", "Library", "Fonts", "STHeiti Light.ttc"),
    _host_path("System", "Library", "Fonts", "STHeiti Medium.ttc"),
    _host_path("System", "Library", "Fonts", "PingFang.ttc"),
    _host_path("usr", "share", "fonts", "opentype", "noto", "NotoSansCJK-Regular.ttc"),
    _host_path("Windows", "Fonts", "msyh.ttc"),
)
BG_TOP = (10, 15, 31)
BG_BOTTOM = (22, 29, 51)
RED = (229, 50, 45)
RED_LIGHT = (255, 107, 94)
WHITE = (245, 247, 252)
MUTED = (201, 209, 230)


def load_font(size, bold=True):
    for candidate in BOLD_FONTS if bold else LIGHT_FONTS:
        path = Path(candidate)
        if not path.is_file():
            continue
        try:
            return ImageFont.truetype(str(path), size=size, index=0)
        except OSError:
            continue
    raise SystemExit("找不到可用的中文字体；请先安装 Noto Sans CJK 或微软雅黑")


def text_size(draw, text, font):
    box = draw.textbbox((0, 0), text, font=font, anchor="lt")
    return box[2] - box[0], box[3] - box[1]


def fit_font(draw, text, max_width, max_size, min_size=20, bold=True):
    for size in range(max_size, min_size - 1, -2):
        font = load_font(size, bold=bold)
        width, _ = text_size(draw, text, font)
        if width <= max_width:
            return font
    return load_font(min_size, bold=bold)


def gradient(width, height):
    image = Image.new("RGB", (width, height), BG_TOP)
    pixels = image.load()
    for y in range(height):
        ratio = y / max(1, height - 1)
        color = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * ratio) for i in range(3))
        for x in range(width):
            pixels[x, y] = color
    return image


def make_avatar(path, top, bottom, size=180):
    canvas = 512
    image = gradient(canvas, canvas)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 84, canvas), fill=RED)
    top_font = fit_font(draw, top, 330, 220, 80)
    draw.text((120, 92), top, font=top_font, fill=WHITE, anchor="lt")
    bottom_font = fit_font(draw, bottom, 330, 66, 28, bold=False)
    draw.text((120, 330), bottom, font=bottom_font, fill=MUTED, anchor="lt")
    draw.rounded_rectangle((120, 414, 408, 426), radius=6, fill=RED_LIGHT)
    if size != canvas:
        image = image.resize((size, size), Image.LANCZOS)
    image.save(path, "PNG")


def make_cover(path, kicker, title, left, right, foot):
    width, height = 1146, 717
    image = gradient(width, height)
    draw = ImageDraw.Draw(image)
    draw.polygon([(0, 0), (356, 0), (228, height), (0, height)], fill=RED)
    draw.text((54, 48), "2026", font=load_font(74), fill=WHITE, anchor="lt")
    draw.text((58, 140), "AI", font=load_font(96), fill=WHITE, anchor="lt")
    draw.text((58, 258), "年度盘点", font=load_font(34, bold=False), fill=(255, 220, 214), anchor="lt")

    kicker_font = fit_font(draw, kicker, 640, 40, 24, bold=False)
    draw.text((420, 82), kicker, font=kicker_font, fill=(255, 180, 168), anchor="lt")
    title_font = fit_font(draw, title, 660, 112, 56)
    draw.text((418, 150), title, font=title_font, fill=WHITE, anchor="lt")
    draw.rounded_rectangle((420, 292, 900, 302), radius=5, fill=RED_LIGHT)

    left_font = fit_font(draw, left, 620, 78, 40)
    draw.text((420, 352), left, font=left_font, fill=WHITE, anchor="lt")
    right_font = fit_font(draw, right, 620, 78, 40)
    draw.text((420, 462), right, font=right_font, fill=RED_LIGHT, anchor="lt")

    foot_font = fit_font(draw, foot, 650, 32, 20, bold=False)
    draw.text((420, 616), foot, font=foot_font, fill=MUTED, anchor="lt")
    image.save(path, "PNG")


def make_cover_4x3(path, kicker, title, left, right, foot):
    width, height = 1200, 900
    image = gradient(width, height)
    draw = ImageDraw.Draw(image)
    draw.polygon([(0, 0), (390, 0), (250, height), (0, height)], fill=RED)
    draw.text((58, 66), "2026", font=load_font(84), fill=WHITE, anchor="lt")
    draw.text((62, 178), "AI", font=load_font(104), fill=WHITE, anchor="lt")
    draw.text((62, 318), "年度盘点", font=load_font(38, bold=False), fill=(255, 220, 214), anchor="lt")

    kicker_font = fit_font(draw, kicker, 680, 44, 24, bold=False)
    draw.text((458, 128), kicker, font=kicker_font, fill=(255, 180, 168), anchor="lt")
    title_font = fit_font(draw, title, 700, 120, 56)
    draw.text((456, 218), title, font=title_font, fill=WHITE, anchor="lt")
    draw.rounded_rectangle((460, 390, 980, 402), radius=5, fill=RED_LIGHT)

    left_font = fit_font(draw, left, 660, 84, 40)
    draw.text((460, 468), left, font=left_font, fill=WHITE, anchor="lt")
    right_font = fit_font(draw, right, 660, 84, 40)
    draw.text((460, 598), right, font=right_font, fill=RED_LIGHT, anchor="lt")

    foot_font = fit_font(draw, foot, 680, 34, 20, bold=False)
    draw.text((460, 792), foot, font=foot_font, fill=MUTED, anchor="lt")
    image.save(path, "PNG")


def make_banner(path, brand, sub):
    width, height = 2560, 400
    image = gradient(width, height)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((120, 80, 134, 320), radius=7, fill=RED)
    brand_font = fit_font(draw, brand, 1900, 112, 56)
    draw.text((184, 78), brand, font=brand_font, fill=WHITE, anchor="lt")
    sub_font = fit_font(draw, sub, 2000, 46, 24, bold=False)
    draw.text((188, 232), sub, font=sub_font, fill=MUTED, anchor="lt")
    draw.rounded_rectangle((188, 312, 820, 322), radius=5, fill=RED_LIGHT)
    image.save(path, "PNG")


def main():
    parser = argparse.ArgumentParser(description="B站账号三件套生成")
    parser.add_argument("--out-dir", default="assets", help="输出目录")
    parser.add_argument("--avatar-size", type=int, default=180, help="头像边长；B站上传页要求 180")
    parser.add_argument("--brand", default="AI效率实测", help="品牌名")
    parser.add_argument("--avatar-top", default="AI", help="头像主字")
    parser.add_argument("--avatar-bottom", default="效率实测", help="头像副字")
    parser.add_argument("--cover-size", choices=("16:9", "4:3"), default="16:9", help="封面比例；B站同时展示 4:3 与 16:9")
    parser.add_argument("--cover-kicker", default="2026 年度 AI 工具盘点", help="封面眉题")
    parser.add_argument("--cover-title", default="AI工具红黑榜", help="封面主标题")
    parser.add_argument("--cover-left", default="5 个留下", help="封面左结论")
    parser.add_argument("--cover-right", default="3 类别碰", help="封面右结论")
    parser.add_argument("--cover-foot", default="真实实测 · 不恰饭 · 录屏为证", help="封面脚注")
    parser.add_argument("--banner-sub", default="工具实测 · 工作流拆解 · 避坑红黑榜", help="横幅副标题")
    args = parser.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    avatar = out / "avatar.png"
    cover = out / "cover.png"
    banner = out / "banner.png"

    make_avatar(avatar, args.avatar_top, args.avatar_bottom, args.avatar_size)
    if args.cover_size == "4:3":
        make_cover_4x3(cover, args.cover_kicker, args.cover_title, args.cover_left, args.cover_right, args.cover_foot)
        cover_size = [1200, 900]
    else:
        make_cover(cover, args.cover_kicker, args.cover_title, args.cover_left, args.cover_right, args.cover_foot)
        cover_size = [1146, 717]
    make_banner(banner, args.brand, args.banner_sub)

    manifest = {
        "avatar": {"path": str(avatar), "size": [args.avatar_size, args.avatar_size]},
        "cover": {"path": str(cover), "size": cover_size},
        "banner": {"path": str(banner), "size": [2560, 400]},
        "brand": args.brand,
    }
    (out / "assets.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
