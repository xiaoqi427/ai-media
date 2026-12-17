#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""投稿包装检查：标题、标签、简介、封面、定时发布。

用法：
  python3 tools/bili_package_check.py --title "..." --tags "AI,效率" --desc-file desc.txt
  python3 tools/bili_package_check.py ... --cover cover.png --scheduled-at 2026-12-15T20:30 --ai

只读本地文件；不上传、不登录、不写账号。退出码 1 表示有 FAIL 项。
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

TITLE_LIMIT = 30
TAG_MIN, TAG_MAX = 5, 8
CORE_WORDS = ("AI", "人工智能", "效率", "工具", "实测", "红黑榜")
BANNED = ("震惊", "不看后悔", "史上最强", "全网第一", "绝对有效", "保证", "100%")
CHAPTER_RE = re.compile(r"(?m)^\s*\d{1,2}:\d{2}")


def check(title, tags, desc, cover, scheduled, ai, commercial):
    rows = []

    def add(level, field, message):
        rows.append((level, field, message))

    if not title.strip():
        add("FAIL", "标题", "标题为空")
    else:
        if len(title) > TITLE_LIMIT:
            add("WARN", "标题", str(len(title)) + " 字，超过 " + str(TITLE_LIMIT) + " 字建议值")
        if not any(word.lower() in title.lower() for word in CORE_WORDS):
            add("WARN", "标题", "前段缺少核心词（AI/工具/效率/实测/红黑榜）")
        if any(word in title for word in BANNED):
            add("FAIL", "标题", "含高风险夸张词，容易降权或被评论区反噬")
        if len(title) > 80:
            add("FAIL", "标题", "过长，投稿页可能截断")

    if not (TAG_MIN <= len(tags) <= TAG_MAX):
        add("WARN", "标签", str(len(tags)) + " 个，建议 " + str(TAG_MIN) + "–" + str(TAG_MAX) + " 个")
    if len(set(tags)) != len(tags):
        add("WARN", "标签", "存在重复标签")
    if not any(tag in ("AI", "人工智能") for tag in tags):
        add("WARN", "标签", "缺少 AI/人工智能核心标签")

    if not desc.strip():
        add("FAIL", "简介", "简介为空")
    else:
        if len(desc) > 2000:
            add("FAIL", "简介", "超过 2000 字，投稿页可能截断")
        elif len(desc) > 1800:
            add("WARN", "简介", "接近 2000 字上限")
        if ai and not any(word in desc for word in ("AI", "人工智能", "生成")):
            add("WARN", "简介", "使用了 AI 制作但简介未说明")
        if commercial and not any(word in desc for word in ("商业", "赞助", "推广", "合作")):
            add("FAIL", "简介", "含商业合作但未披露")
        if len(CHAPTER_RE.findall(desc)) < 3:
            add("WARN", "简介", "章节时间点少于 3 个，长视频建议补章节")

    if cover:
        path = Path(cover)
        if not path.is_file():
            add("FAIL", "封面", "文件不存在：" + str(path))
        else:
            try:
                from PIL import Image

                with Image.open(path) as image:
                    width, height = image.size
                if (width, height) != (1146, 717):
                    add("WARN", "封面", "尺寸 " + str(width) + "x" + str(height) + "，建议 1146x717")
                if path.stat().st_size > 2 * 1024 * 1024:
                    add("WARN", "封面", "文件超过 2 MB，可能上传失败")
            except ImportError:
                add("WARN", "封面", "未安装 Pillow，跳过尺寸检查")
            except Exception as exc:  # noqa: BLE001
                add("FAIL", "封面", "无法读取：" + str(exc))

    if scheduled:
        try:
            moment = datetime.fromisoformat(scheduled)
            if moment.hour not in (20, 21):
                add("WARN", "定时", "计划 " + moment.strftime("%H:%M") + "，科技/知识优先 20:00–21:00")
        except ValueError:
            add("FAIL", "定时", "时间格式应为 YYYY-MM-DDTHH:MM")

    if not rows:
        rows.append(("PASS", "全部", "未发现明显问题"))
    return rows


def main():
    parser = argparse.ArgumentParser(description="B站投稿包装检查")
    parser.add_argument("--title", default="", help="标题")
    parser.add_argument("--tags", default="", help="逗号分隔的标签")
    parser.add_argument("--desc-file", default="", help="简介文本文件")
    parser.add_argument("--cover", default="", help="封面图片路径")
    parser.add_argument("--scheduled-at", default="", help="定时发布时间，ISO 格式")
    parser.add_argument("--ai", action="store_true", help="含 AI 生成内容")
    parser.add_argument("--commercial", action="store_true", help="含商业合作")
    args = parser.parse_args()

    desc = ""
    if args.desc_file:
        desc = Path(args.desc_file).read_text(encoding="utf-8")
    tags = [item.strip() for item in args.tags.split(",") if item.strip()]

    rows = check(args.title, tags, desc, args.cover, args.scheduled_at, args.ai, args.commercial)
    print("| 级别 | 字段 | 说明 |")
    print("|---|---|---|")
    for level, field, message in rows:
        print("| " + level + " | " + field + " | " + message + " |")
    sys.exit(1 if any(level == "FAIL" for level, _, _ in rows) else 0)


if __name__ == "__main__":
    main()
