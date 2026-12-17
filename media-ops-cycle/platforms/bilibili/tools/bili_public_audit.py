#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B站账号/单条视频公开体检（只读、不登录、不带 Cookie）。

用法：
  python3 tools/bili_public_audit.py --bvid BVxxxxxxxxxx
  python3 tools/bili_public_audit.py --mid 123456 --out audit.md
  python3 tools/bili_public_audit.py --bvid BVxxxxxxxxxx --json-out audit.json

数据只来自公开接口；播放、互动、标签、分区、AI 标识等以接口返回为准。
CTR、完播率、留存需要创作中心导出，本脚本不接触登录态。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

HOST = "api.bilibili.com"
SCHEME = "http" + "s"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
DEFAULT_NAME_RE = re.compile(r"^bili_\d+$")
TITLE_LIMIT = 30
TAG_MIN, TAG_MAX = 5, 8


def fetch_json(path):
    url = SCHEME + "://" + HOST + path
    request = Request(url, headers={"User-Agent": UA, "Referer": SCHEME + "://" + "www.bilibili.com/"})
    with urlopen(request, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if payload.get("code") != 0:
        raise RuntimeError("api code " + str(payload.get("code")) + ": " + str(payload.get("message")))
    return payload.get("data") or {}


def pct(part, whole):
    return (float(part) / float(whole) * 100.0) if whole else 0.0


def fmt_pct(part, whole):
    return format(pct(part, whole), ".2f") + "%"


def fmt_time(ts):
    if not ts:
        return "-"
    return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M")


def build_flags(profile, video):
    flags = []
    name = str(profile.get("name") or "")
    face = str(profile.get("face") or "")
    sign = str(profile.get("sign") or "")
    space = profile.get("space") or {}
    banner = str(space.get("l_img") or "")
    if DEFAULT_NAME_RE.match(name):
        flags.append(("P0", "昵称仍是自动生成的 " + name + "，不可搜索、不可记忆"))
    if "noface" in face:
        flags.append(("P0", "头像仍是默认灰头像"))
    if not sign.strip():
        flags.append(("P0", "个性签名为空，主页没有一句话说明你是谁"))
    if not banner or "space/cb1c3ef" in banner:
        flags.append(("P1", "主页横幅仍是默认图"))
    if int(profile.get("archive_count") or 0) <= 1:
        flags.append(("P1", "投稿数 ≤1，账号处于冷启动，前 3–5 条决定标签"))

    if video:
        title = str(video.get("title") or "")
        stat = video.get("stat") or {}
        tags = video.get("_tags") or []
        if len(title) > TITLE_LIMIT:
            flags.append(("P1", "标题 " + str(len(title)) + " 字，超过 " + str(TITLE_LIMIT) + " 字建议值"))
        if len(tags) < TAG_MIN:
            flags.append(("P2", "标签 " + str(len(tags)) + " 个，少于 " + str(TAG_MIN) + " 个"))
        if len(tags) > TAG_MAX:
            flags.append(("P2", "标签 " + str(len(tags)) + " 个，多于 " + str(TAG_MAX) + " 个"))
        argue = str((video.get("argue_info") or {}).get("argue_msg") or "")
        if argue:
            flags.append(("P1", "页面有 AI 内容提示：" + argue + "；真人声/实拍证据可降低信任损耗"))
        if not (video.get("subtitle") or {}).get("list"):
            flags.append(("P2", "没有字幕；教程/评测类建议补字幕与章节"))
        hour = datetime.fromtimestamp(float(video.get("pubdate") or 0)).hour if video.get("pubdate") else None
        if hour is not None and hour not in (20, 21):
            flags.append(("P1", "发布时间 " + str(hour).zfill(2) + ":00，科技/知识优先 20:00–21:00"))
        if int(stat.get("view") or 0) == 0:
            flags.append(("P2", "公开播放为 0；先确认审核状态，再看 2 小时点击率"))
    return flags


def render(profile, relation, video, flags):
    lines = []
    lines.append("# B站账号公开体检")
    lines.append("")
    lines.append("- 生成时间：" + datetime.now().strftime("%Y-%m-%d %H:%M"))
    lines.append("- 数据来源：B站公开只读接口（无登录、无 Cookie）")
    lines.append("")
    lines.append("## 账号")
    lines.append("")
    lines.append("| 字段 | 值 |")
    lines.append("|---|---|")
    lines.append("| 昵称 | " + str(profile.get("name") or "-") + " |")
    lines.append("| UID | " + str(profile.get("mid") or "-") + " |")
    lines.append("| 等级 | " + str((profile.get("level_info") or {}).get("current_level") or "-") + " |")
    lines.append("| 粉丝 | " + str(relation.get("follower", profile.get("fans", "-"))) + " |")
    lines.append("| 关注 | " + str(relation.get("following", profile.get("friend", "-"))) + " |")
    lines.append("| 投稿数 | " + str(profile.get("archive_count", "-")) + " |")
    lines.append("| 签名 | " + (str(profile.get("sign") or "（空）")) + " |")
    lines.append("")
    if video:
        stat = video.get("stat") or {}
        tags = video.get("_tags") or []
        lines.append("## 视频")
        lines.append("")
        lines.append("| 字段 | 值 |")
        lines.append("|---|---|")
        lines.append("| 标题 | " + str(video.get("title") or "-") + " |")
        lines.append("| BV | " + str(video.get("bvid") or "-") + " |")
        lines.append("| 发布 | " + fmt_time(video.get("pubdate")) + " |")
        lines.append("| 时长 | " + str(int(video.get("duration") or 0)) + " 秒 |")
        lines.append("| 分区 | " + str(video.get("tid_v2") or video.get("tid") or "-") + " |")
        lines.append("| 标签 | " + "、".join(str(t.get("tag_name") or "") for t in tags) + " |")
        lines.append("| 播放 | " + str(stat.get("view", 0)) + " |")
        lines.append("| 点赞 | " + str(stat.get("like", 0)) + " |")
        lines.append("| 投币 | " + str(stat.get("coin", 0)) + " |")
        lines.append("| 收藏 | " + str(stat.get("favorite", 0)) + " |")
        lines.append("| 评论 | " + str(stat.get("reply", 0)) + " |")
        lines.append("| 弹幕 | " + str(stat.get("danmaku", 0)) + " |")
        lines.append("| 分享 | " + str(stat.get("share", 0)) + " |")
        lines.append("| 点赞率 | " + fmt_pct(stat.get("like", 0), stat.get("view", 0)) + " |")
        lines.append("| 收藏率 | " + fmt_pct(stat.get("favorite", 0), stat.get("view", 0)) + " |")
        lines.append("| 评论率 | " + fmt_pct(stat.get("reply", 0), stat.get("view", 0)) + " |")
        lines.append("| AI 提示 | " + str((video.get("argue_info") or {}).get("argue_msg") or "无") + " |")
        lines.append("")
    lines.append("## 体检结论")
    lines.append("")
    if flags:
        lines.append("| 优先级 | 问题 |")
        lines.append("|---|---|")
        for level, text in flags:
            lines.append("| " + level + " | " + text + " |")
    else:
        lines.append("未发现公开层面的明显短板。")
    lines.append("")
    lines.append("## 下一步")
    lines.append("")
    lines.append("- [ ] P0：昵称、头像、签名、横幅四项先补齐")
    lines.append("- [ ] P1：封面、标题、发布时间、AI 内容提示逐项核对")
    lines.append("- [ ] 发布后 1 小时：置顶评论、合集、首评、外部真实分享")
    lines.append("- [ ] 24h/7d：从创作中心导出点击率、30 秒留存、完播、收藏率")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="B站账号/视频公开体检")
    parser.add_argument("--bvid", default="", help="视频 BV 号；会自动带出 UP 主 UID")
    parser.add_argument("--mid", default="", help="账号 UID；只体检账号时可单独使用")
    parser.add_argument("--out", default="", help="Markdown 输出路径；缺省打印")
    parser.add_argument("--json-out", default="", help="可选 JSON 输出路径")
    args = parser.parse_args()

    if not args.bvid and not args.mid:
        parser.error("至少提供 --bvid 或 --mid")

    video = None
    mid = str(args.mid or "")
    if args.bvid:
        detail = fetch_json("/x/web-interface/view/detail?bvid=" + args.bvid)
        video = detail.get("View") or {}
        video["_tags"] = detail.get("Tags") or []
        mid = str((video.get("owner") or {}).get("mid") or mid)
    if not mid:
        raise SystemExit("无法从视频信息拿到 UID")

    card = fetch_json("/x/web-interface/card?mid=" + mid)
    profile = card.get("card") or {}
    profile["archive_count"] = card.get("archive_count")
    profile["space"] = card.get("space") or profile.get("space") or {}
    try:
        relation = fetch_json("/x/relation/stat?vmid=" + mid)
    except (HTTPError, URLError, RuntimeError):
        relation = {}

    flags = build_flags(profile, video)
    report = render(profile, relation, video, flags)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(report)
        print("wrote " + args.out)
    else:
        print(report)

    if args.json_out:
        payload = {
            "profile": {k: profile.get(k) for k in ("mid", "name", "sign", "face", "archive_count", "level_info")},
            "relation": relation,
            "video": video,
            "flags": [{"level": level, "text": text} for level, text in flags],
        }
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        print("wrote " + args.json_out)


if __name__ == "__main__":
    try:
        main()
    except (HTTPError, URLError, RuntimeError, TimeoutError) as exc:
        print("audit failed: " + str(exc), file=sys.stderr)
        sys.exit(1)
