#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B站爆款扫描底稿：拉公开热门榜，输出 Markdown 底稿（只读、不登录、不带 Cookie）。

用法：
  python3 scripts/hot_scan.py --out <content-studio>/<item-id>/hot-scan.md
  python3 scripts/hot_scan.py --top 40 --keywords "AI,人工智能,工具"

底稿只是数据与候选；按 templates/hot-scan.md 补齐拆解、共性规律、
方法论增量与候选选题后，才能进入选题阶段。
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

HOST = "api.bilibili.com"
SCHEME = "http" + "s"
REFERER = SCHEME + "://" + "www.bilibili.com/"
POPULAR_PATH = "/x/web-interface/popular?ps=50&pn=1"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
DEFAULT_KEYWORDS = "AI,人工智能,工具,科技,数码,实测,测评,教程,效率"


def fetch_json(path):
    url = SCHEME + "://" + HOST + path
    request = Request(url, headers={"User-Agent": UA, "Referer": REFERER})
    with urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def fmt_duration(seconds):
    total = int(seconds or 0)
    minutes, rest = divmod(total, 60)
    return str(minutes) + "m" + str(rest).zfill(2) + "s"


def fmt_int(value):
    return format(int(value or 0), ",")


def rate(part, whole):
    return (float(part) / float(whole)) if whole else 0.0


def fmt_rate(value):
    return format(value, ".2%") if value else "-"


def clean(text):
    return " ".join(str(text or "").split()).replace("|", "\\|")


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else 0


def collect(items):
    now = time.time()
    rows = []
    for item in items:
        stat = item.get("stat") or {}
        owner = item.get("owner") or {}
        pubdate = float(item.get("pubdate") or now)
        rows.append(
            {
                "title": clean(item.get("title")),
                "bvid": item.get("bvid", ""),
                "tname": clean(item.get("tname")),
                "owner": clean(owner.get("name")),
                "duration": int(item.get("duration") or 0),
                "age_days": max(0.0, (now - pubdate) / 86400.0),
                "hour": datetime.fromtimestamp(pubdate).hour,
                "view": int(stat.get("view") or 0),
                "like": int(stat.get("like") or 0),
                "coin": int(stat.get("coin") or 0),
                "favorite": int(stat.get("favorite") or 0),
                "reply": int(stat.get("reply") or 0),
                "danmaku": int(stat.get("danmaku") or 0),
            }
        )
    return rows


def render(rows, keywords, top):
    durations = [row["duration"] for row in rows]
    ages = [row["age_days"] for row in rows]
    views = [row["view"] for row in rows]
    like_rates = [rate(row["like"], row["view"]) for row in rows]
    coin_rates = [rate(row["coin"], row["view"]) for row in rows]
    fav_rates = [rate(row["favorite"], row["view"]) for row in rows]
    hours = {}
    for row in rows:
        hours[row["hour"]] = hours.get(row["hour"], 0) + 1
    top_hours = sorted(hours.items(), key=lambda item: (-item[1], item[0]))[:3]

    matched = [
        row
        for row in rows
        if any(keyword.lower() in (row["title"] + " " + row["tname"]).lower() for keyword in keywords)
    ]
    matched_sorted = sorted(matched, key=lambda row: (rate(row["like"], row["view"]), row["view"]), reverse=True)

    lines = []
    lines.append("# 爆款扫描底稿（自动生成）")
    lines.append("")
    lines.append("- 生成时间：" + datetime.now().strftime("%Y-%m-%d %H:%M"))
    lines.append("- 数据来源：B站实时热门公开榜（只读、无登录）")
    lines.append("- 样本量：" + str(len(rows)))
    lines.append("- 同赛道匹配：" + str(len(matched)) + "（关键词：" + "、".join(keywords) + "）")
    lines.append("")
    lines.append("> 本文件只是底稿；按 templates/hot-scan.md 补齐拆解、共性规律、方法论增量与候选选题后，才能进入选题阶段。")
    lines.append("")

    lines.append("## 样本总览")
    lines.append("")
    lines.append("| # | 标题 | 分区 | UP主 | 时长 | 发布 | 播放 | 点赞率 | 投币率 | 收藏率 | bvid |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for index, row in enumerate(rows[:top], start=1):
        lines.append(
            "| "
            + " | ".join(
                [
                    str(index),
                    row["title"],
                    row["tname"],
                    row["owner"],
                    fmt_duration(row["duration"]),
                    str(int(round(row["age_days"]))) + "天前",
                    fmt_int(row["view"]),
                    fmt_rate(rate(row["like"], row["view"])),
                    fmt_rate(rate(row["coin"], row["view"])),
                    fmt_rate(rate(row["favorite"], row["view"])),
                    row["bvid"],
                ]
            )
            + " |"
        )
    lines.append("")
    lines.append("- 时长中位数：" + fmt_duration(median(durations)) + "（最短 " + fmt_duration(min(durations)) + "，最长 " + fmt_duration(max(durations)) + "）")
    lines.append(
        "- 发布年龄中位数："
        + str(int(round(median(ages))))
        + " 天；≤7 天占比："
        + fmt_rate(sum(1 for age in ages if age <= 7) / len(ages))
    )
    lines.append(
        "- 播放中位数："
        + fmt_int(median(views))
        + "；点赞率中位数："
        + fmt_rate(median(like_rates))
        + "；投币率中位数："
        + fmt_rate(median(coin_rates))
        + "；收藏率中位数："
        + fmt_rate(median(fav_rates))
    )
    lines.append(
        "- 发布时段 Top3（本地时间）："
        + "、".join(str(hour).zfill(2) + ":00 × " + str(count) for hour, count in top_hours)
    )
    lines.append("")

    lines.append("## 同赛道候选（按点赞率排序，最多 10 条）")
    lines.append("")
    if matched_sorted:
        lines.append("| # | 标题 | UP主 | 时长 | 播放 | 点赞率 | 投币率 | 收藏率 | 评论 | 弹幕 |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|")
        for index, row in enumerate(matched_sorted[:10], start=1):
            lines.append(
                "| "
                + " | ".join(
                    [
                        str(index),
                        row["title"],
                        row["owner"],
                        fmt_duration(row["duration"]),
                        fmt_int(row["view"]),
                        fmt_rate(rate(row["like"], row["view"])),
                        fmt_rate(rate(row["coin"], row["view"])),
                        fmt_rate(rate(row["favorite"], row["view"])),
                        fmt_int(row["reply"]),
                        fmt_int(row["danmaku"]),
                    ]
                )
                + " |"
            )
    else:
        lines.append("未匹配到同赛道条目；请放宽关键词，或手动补充同类 UP 主近期稿件。")
    lines.append("")

    if len(matched) < 5:
        lines.append("> 同赛道样本不足 5 条：建议补扫同分区排行榜与对标 UP 主近 30 天稿件，再写扫描卡。")
        lines.append("")

    lines.append("## 下一步")
    lines.append("")
    lines.append("- [ ] 按 90 秒拆解卡拆 5–10 条同赛道爆款")
    lines.append("- [ ] 写共性规律与方法论增量（新规律需 ≥3 条不同 UP 主重复）")
    lines.append("- [ ] 产 3–5 个候选选题并选定下一期")
    lines.append("- [ ] 把结论回填 item.json 的 trend_scan 字段")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="B站爆款扫描底稿")
    parser.add_argument("--out", default="", help="输出 Markdown 路径；缺省打印到标准输出")
    parser.add_argument("--top", type=int, default=30, help="总览表展示条数（统计仍用全样本）")
    parser.add_argument("--keywords", default=DEFAULT_KEYWORDS, help="同赛道关键词，逗号分隔")
    args = parser.parse_args()

    try:
        payload = fetch_json(POPULAR_PATH)
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        print("扫描失败：热门榜不可用（" + str(exc) + "）", file=sys.stderr)
        return 2

    items = (payload.get("data") or {}).get("list") or []
    if len(items) < 5:
        print("扫描失败：有效样本不足（" + str(len(items)) + " 条）", file=sys.stderr)
        return 2

    keywords = [word.strip() for word in args.keywords.split(",") if word.strip()]
    report = render(collect(items), keywords or [DEFAULT_KEYWORDS], max(1, args.top))

    if args.out:
        path = Path(args.out).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report, encoding="utf-8")
        print("已写入 " + str(path))
    else:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
