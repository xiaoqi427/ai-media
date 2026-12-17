#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地检查标题、脚本、文章、文案。只读文本，不联网。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCHEME = "http" + "://"
SCHEME_TLS = "https" + "://"

ERROR_PATTERNS = [
    ("绝对化", re.compile(r"全国第一|行业第一|销量第一|排名第一|全球第一|100%|百分百|永久|根治|稳赚|零风险|国家级|顶级")),
    ("虚假承诺", re.compile(r"保证(?:赚|收益|涨粉|爆|成功)|看完必|三天涨|一夜暴富|包治")),
]
WARN_PATTERNS = [
    ("夸张词", re.compile(r"震惊|必看|速看|疯传|炸裂|逆天|封神|史上最")),
    ("绝对化边缘", re.compile(r"最好|最强|最优|最低价|最高级|绝对|万能|保证")),
]
CTA_WORDS = ["关注", "评论", "收藏", "转发", "点击", "进直播间", "看合集", "私信", "领取", "下单", "预约", "留言"]
HOOK_WORDS = ["？", "?", "你", "别再", "为什么", "如何", "3", "三", "第一", "千万", "不要", "错", "亏", "省", "赚", "结果", "真相", "其实", "如果", "有没有"]
AI_WORDS = ["AI", "人工智能", "数字人", "合成", "声明"]


def read_text(args):
    if getattr(args, "text", None):
        return args.text
    path = Path(args.file)
    if not path.is_file():
        raise FileNotFoundError(str(path))
    return path.read_text(encoding="utf-8")


def pattern_hits(text, patterns, level):
    hits = []
    for label, pattern in patterns:
        found = sorted(set(pattern.findall(text)))
        if found:
            hits.append({"level": level, "label": label, "found": found})
    return hits


def add_result(result, level, label, detail):
    entry = {"level": level, "label": label, "detail": detail}
    if level == "error":
        result["errors"].append(entry)
    else:
        result["warnings"].append(entry)


def check_title(args):
    text = read_text(args).strip()
    result = {"ok": True, "errors": [], "warnings": [], "signals": {}}
    if not text:
        add_result(result, "error", "空标题", "标题不能为空")
    if "\n" in text:
        add_result(result, "error", "多行标题", "标题必须是一行")
    limit = 16 if args.platform == "video" else 64
    minimum = 6 if args.platform == "video" else 1
    if len(text) < minimum:
        add_result(result, "error", "标题过短", "当前 %d 字，至少 %d 字" % (len(text), minimum))
    if len(text) > limit:
        add_result(result, "error", "标题过长", "当前 %d 字，上限 %d 字" % (len(text), limit))
    if re.search(r"[!！?？]{2,}", text):
        add_result(result, "warning", "标点过密", "连续感叹号/问号容易像标题党")
    if SCHEME in text or SCHEME_TLS in text:
        add_result(result, "error", "标题含链接", "标题不要放网址")
    result["errors"].extend(pattern_hits(text, ERROR_PATTERNS, "error"))
    result["warnings"].extend(pattern_hits(text, WARN_PATTERNS, "warning"))
    result["signals"] = {
        "length": len(text),
        "has_number": bool(re.search(r"\d|[一二三四五六七八九十]", text)),
        "has_question": "?" in text or "？" in text,
        "has_contrast": any(word in text for word in ["但", "却", "反而", "同样", "对比", "不如", "其实"]),
    }
    if not result["signals"]["has_number"] and not result["signals"]["has_question"] and not result["signals"]["has_contrast"]:
        add_result(result, "warning", "缺少张力信号", "没有数字、疑问或对比，可能不够具体")
    result["ok"] = not result["errors"]
    return result


def check_script(args):
    text = read_text(args)
    result = {"ok": True, "errors": [], "warnings": [], "signals": {}}
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        add_result(result, "error", "空脚本", "脚本不能为空")
        result["ok"] = False
        return result
    head = " ".join(lines[:3])
    if not any(word in head for word in HOOK_WORDS):
        add_result(result, "warning", "前 3 行未见钩子", "0–3 秒要给结果/冲突/问题/证据")
    if not any(word in text for word in CTA_WORDS):
        add_result(result, "warning", "未见 CTA", "结尾给一个具体下一步")
    if "镜号" not in text and not re.search(r"\|\s*1\s*\|", text):
        add_result(result, "warning", "未见分镜表", "建议补镜号/画面/台词/字幕/素材来源")
    if "字幕" not in text:
        add_result(result, "warning", "未提字幕", "短视频需要字幕与错字检查")
    if not any(word in text for word in AI_WORDS):
        add_result(result, "warning", "未提 AI 声明", "有 AI 画面/配音/数字人时必须声明")
    result["errors"].extend(pattern_hits(text, ERROR_PATTERNS, "error"))
    result["warnings"].extend(pattern_hits(text, WARN_PATTERNS, "warning"))
    long_lines = [len(line) for line in lines if len(line) > 120]
    if long_lines:
        add_result(result, "warning", "长行", "有 %d 行超过 120 字，口播/字幕可能难读" % len(long_lines))
    chinese = len(re.findall(r"[\u4e00-\u9fff]", text))
    estimate = round(chinese / 4.0, 1)
    result["signals"] = {"chinese_chars": chinese, "estimated_seconds": estimate, "lines": len(lines)}
    if args.duration:
        low, high = args.duration * 0.7, args.duration * 1.3
        if not low <= estimate <= high:
            add_result(result, "warning", "时长偏差", "估算 %.1f 秒，与目标 %d 秒偏差较大" % (estimate, args.duration))
    result["ok"] = not result["errors"]
    return result


def check_article(args):
    text = read_text(args)
    result = {"ok": True, "errors": [], "warnings": [], "signals": {}}
    title = args.title or ""
    if not title:
        match = re.search(r"^#\s+(.+)$", text, re.M)
        title = match.group(1).strip() if match else ""
    digest = args.digest or ""
    if not title:
        add_result(result, "error", "缺标题", "用 --title 或 Markdown 一级标题")
    if len(title) > 64:
        add_result(result, "error", "标题过长", "当前 %d 字，上限 64 字" % len(title))
    if digest and len(digest) > 120:
        add_result(result, "error", "摘要过长", "当前 %d 字，上限 120 字" % len(digest))
    if len(text) > 20000:
        add_result(result, "error", "正文过长", "当前 %d 字，常见上限 20000 字" % len(text))
    headings = len(re.findall(r"^##\s+", text, re.M))
    images = len(re.findall(r"!\[", text))
    paragraphs = len([p for p in re.split(r"\n\s*\n", text) if p.strip()])
    if headings == 0:
        add_result(result, "warning", "缺小标题", "长文建议 3–5 个小标题")
    if images == 0:
        add_result(result, "warning", "缺配图", "公众号图文建议至少 1 张配图")
    if paragraphs < 3:
        add_result(result, "warning", "段落过少", "检查是否一整段到底")
    if SCHEME in text or SCHEME_TLS in text:
        add_result(result, "warning", "外部链接", "公众号外部链接受白名单限制，发布前确认")
    if not any(word in text for word in AI_WORDS):
        add_result(result, "warning", "未提 AI 声明", "有 AI 生成内容时需按页面要求声明")
    result["errors"].extend(pattern_hits(text, ERROR_PATTERNS, "error"))
    result["warnings"].extend(pattern_hits(text, WARN_PATTERNS, "warning"))
    result["signals"] = {"title_length": len(title), "digest_length": len(digest), "headings": headings, "images": images, "paragraphs": paragraphs}
    result["ok"] = not result["errors"]
    return result


def check_copy(args):
    text = read_text(args)
    result = {"ok": True, "errors": [], "warnings": [], "signals": {}}
    if len(text.strip()) < 10:
        add_result(result, "error", "文案过短", "至少写清一个完整意思")
    result["errors"].extend(pattern_hits(text, ERROR_PATTERNS, "error"))
    result["warnings"].extend(pattern_hits(text, WARN_PATTERNS, "warning"))
    if args.commercial and "广告" not in text:
        add_result(result, "warning", "未标广告", "带货/商业推广需标注“广告”")
    if not any(word in text for word in CTA_WORDS):
        add_result(result, "warning", "未见 CTA", "给用户一个具体下一步")
    if re.search(r"\d+%|\d+万|\d+亿|\d+元", text):
        add_result(result, "warning", "数据需来源", "检查销量/价格/百分比/收入是否有依据")
    if not any(word in text for word in AI_WORDS):
        add_result(result, "warning", "未提 AI 声明", "AI 生成文案发布时需声明")
    result["signals"] = {"length": len(text), "has_data": bool(re.search(r"\d+%|\d+万|\d+亿|\d+元", text))}
    result["ok"] = not result["errors"]
    return result


def emit(result, as_json):
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print(("PASS" if result["ok"] else "FAIL") + "  errors=%d warnings=%d" % (len(result["errors"]), len(result["warnings"])))
    for item in result["errors"]:
        print("ERROR  " + item["label"] + " :: " + str(item.get("detail", item.get("found", ""))))
    for item in result["warnings"]:
        print("WARN   " + item["label"] + " :: " + str(item.get("detail", item.get("found", ""))))
    if result.get("signals"):
        print("SIGNALS " + json.dumps(result["signals"], ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="微信内容本地检查（不联网）")
    sub = parser.add_subparsers(dest="command", required=True)

    title = sub.add_parser("title", help="检查标题")
    title.add_argument("--text", help="标题文本")
    title.add_argument("--file", help="标题文件")
    title.add_argument("--platform", choices=["video", "article"], default="video")
    title.add_argument("--json", action="store_true")

    script = sub.add_parser("script", help="检查脚本")
    script.add_argument("--text", help="脚本文本")
    script.add_argument("--file", help="脚本文件")
    script.add_argument("--duration", type=int, help="目标秒数")
    script.add_argument("--json", action="store_true")

    article = sub.add_parser("article", help="检查公众号文章")
    article.add_argument("--text", help="正文文本")
    article.add_argument("--file", help="正文文件")
    article.add_argument("--title", default="", help="标题")
    article.add_argument("--digest", default="", help="摘要")
    article.add_argument("--json", action="store_true")

    copy = sub.add_parser("copy", help="检查文案")
    copy.add_argument("--text", help="文案文本")
    copy.add_argument("--file", help="文案文件")
    copy.add_argument("--commercial", action="store_true", help="是否商业推广")
    copy.add_argument("--json", action="store_true")

    args = parser.parse_args()
    if not getattr(args, "text", None) and not getattr(args, "file", None):
        print("ERROR 需要 --text 或 --file", file=sys.stderr)
        return 2
    try:
        if args.command == "title":
            result = check_title(args)
        elif args.command == "script":
            result = check_script(args)
        elif args.command == "article":
            result = check_article(args)
        else:
            result = check_copy(args)
    except OSError as exc:
        print("ERROR 读取失败: " + str(exc), file=sys.stderr)
        return 2
    emit(result, args.json)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
