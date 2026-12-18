#!/usr/bin/env python3
"""diagnose.py — 自有视频复盘诊断：输入多平台真实数据，按五层漏斗定位漏点并出处方。

用法：
  python3 scripts/diagnose.py <review.json> [--out report.md] [--json]

输入 schema：viral-postmortem.v1（模板见 templates/postmortem.json）。
输出：Markdown 报告或 --json；退出码 0 成功、2 输入校验失败。
诊断只基于输入的真实数字与自检字段；缺数据就写「数据缺口」，不编造。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODELS = ROOT / "models" / "success-models.json"
DEFAULT_BENCHMARKS = ROOT / "models" / "benchmarks.json"
REVIEW_SCHEMA = "viral-postmortem.v1"
DIAG_SCHEMA = "viral-diagnosis.v1"
PLATFORMS = ("bilibili", "douyin", "xiaohongshu", "weixin", "kuaishou")
PLATFORM_LABEL = {"bilibili": "B站", "douyin": "抖音", "xiaohongshu": "小红书", "weixin": "视频号", "kuaishou": "快手"}
STAGE_ORDER = ("distribution", "packaging", "retention", "engagement", "conversion")
STAGE_LABEL = {
    "distribution": "分发",
    "packaging": "点击（包装）",
    "retention": "停留（留存）",
    "engagement": "互动",
    "conversion": "关注（转化）",
}
WEIGHTS = {"packaging": 25, "retention": 30, "engagement": 30, "conversion": 15}
HYPE_WORDS = ("刷屏", "炸裂", "震惊", "必看", "干货满满", "封神", "天花板", "王炸")
GENERIC_WORDS = ("盘点", "合集", "大全", "总结", "指南")
GREETING_RE = re.compile(r"^(大家好|哈喽|hello|hi|我是|欢迎来到|欢迎收看|今天(?:我们|我)?(?:来)?(?:聊|讲|说说))", re.I)
INTERNAL_LABEL_RE = re.compile(r"第\s*[0-9一二三四五六七八九十]+\s*期|[·•][^｜|：:]{1,10}\s*\d{1,2}(?!\d)")

METRIC_ALIASES = {
    "views": ("views", "plays", "reads", "view_count", "play_count"),
    "likes": ("likes", "like", "digg"),
    "comments": ("comments", "comment", "replies", "reply"),
    "shares": ("shares", "share", "forwards", "forward"),
    "favorites": ("favorites", "favourites", "favs", "collects", "collect"),
    "follows": ("follows", "new_followers", "followers_gained"),
    "coins": ("coins", "coin"),
    "danmaku": ("danmaku",),
    "self_comments": ("self_comments",),
    "cover_ctr": ("cover_ctr", "cover_click_rate"),
    "avg_view_ratio": ("avg_view_ratio", "avg_play_ratio", "avg_view_percent", "average_view_ratio"),
    "avg_view_time_sec": ("avg_view_time_sec", "average_view_time_sec", "avg_play_time_sec", "avg_watch_time_sec"),
    "two_sec_bounce": ("two_sec_bounce", "two_sec_bounce_rate"),
    "three_sec_rate": ("three_sec_rate", "three_sec_completion_rate", "3s_completion_rate", "three_sec_retention", "three_sec_view_rate"),
    "complete_rate": ("complete_rate", "finish_rate", "full_completion_rate"),
}

RATE_SPECS = (
    ("like_rate", "likes", "like_rate_min", "点赞率"),
    ("comment_rate", "comments", "comment_rate_min", "评论率"),
    ("share_rate", "shares", "share_rate_min", "转发率"),
    ("fav_rate", "favorites", "fav_rate_min", "收藏率"),
)
RATE_CODE = {
    "like_rate": "like_rate_low",
    "comment_rate": "comment_rate_low",
    "share_rate": "share_rate_low",
    "fav_rate": "fav_rate_low",
}

PRESCRIPTIONS = {
    "distribution_low": {
        "title": "先修分发：别急着加更",
        "action": "播放/阅读连 500 都没到，说明还没进有效流量池：先确认无违规/审核正常，把选题收窄到一个具体结果或具体痛点，发布前先过包装与钩子自检；连续 2 条仍这样，换选题角度，不要继续同一种无效选题或包装。",
        "models": [],
    },
    "packaging_low": {
        "title": "重做包装：封面 + 标题给一个点击理由",
        "action": "封面换成结果对比图/真实截图 + 大数字，3:4 安全区 3 秒可读；标题压到 18 字以内，数字或对象放前 10 字；删掉栏目编号、旧品牌名、空洞热词与「盘点/合集」类泛词，改成具体结果或反常识结论。",
        "models": ["package.result-cover", "package.number-title", "hook.result-first"],
    },
    "retention_low": {
        "title": "重做开头与内容密度：前 3 秒给结果，每段都要有信息增量与证据",
        "action": "不是时长的问题，而在内容不够好：0–3 秒直接给结果/冲突/反常识结论，砍掉寒暄、栏目介绍与片头；每 15–20 秒给一个新信息/证据/反转，删掉重复铺陈、空话和可跳过的段落；4–5 分钟完全可以，只要每段都在推进结论或给可核验细节；用真录屏/数据/前后对比撑住信任。",
        "models": ["hook.result-first", "hook.counter-intuitive", "structure.pasp", "structure.tutorial-step"],
    },
    "three_sec_rate_low": {
        "title": "先修前 3 秒：3 秒完播低与总时长无关，不要先砍时长",
        "action": "3 秒完播率低说明人还没看到内容就走了，是钩子/首帧/封面一致性/前 3 秒节奏的问题，不是总时长太长：不要先砍时长，保持现有总时长做对照，第 0 帧直接给最终结果或最强对比，第一句话 3 秒内说完结果/冲突/账单，封面、首帧、第一句话同一承诺；砍掉 logo 片头、寒暄、栏目介绍和抽象铺垫。修完前 3 秒后若整条完播仍低，再看平均播放时长定位中段，不要用删时长掩盖开头问题。",
        "models": ["hook.result-first", "hook.pain-point", "hook.counter-intuitive"],
    },
    "two_sec_bounce_high": {
        "title": "首帧与封面一致，前 2 秒出现结果画面",
        "action": "封面、首帧、第一句话必须是同一个承诺；不要 logo 片头、空镜或慢热自我介绍。",
        "models": ["hook.pain-point", "hook.result-first"],
    },
    "engagement_low": {
        "title": "补互动设计：给它一个被评论/收藏/转发的理由",
        "action": "结尾给二选一或站队问题，置顶评论放可带走的清单/提示词/下期预告；内容里预设一个纠偏点或争议点；收藏价值用「一张表/一份清单」承接，而不是口头说「建议收藏」。",
        "models": ["interaction.comment-question", "interaction.stance", "interaction.checklist-share"],
    },
    "follow_rate_low": {
        "title": "给关注理由：系列承诺与可复用价值",
        "action": "结尾明确下一条测什么、关注能得到什么；统一栏目名与主页简介，置顶下期投票或清单；不要只靠「点个关注」。",
        "models": ["interaction.checklist-share", "topic.workflow-record"],
    },
    "no_real_demo": {
        "title": "补一手证据：没有实测就别写「实测」",
        "action": "把选题做成真的测试：真实录屏、账单、报错、前后对比，至少给一个可核验的结果；如果只是资讯综述，标题就不能出现「实测」，否则完播与信任双输。",
        "models": ["structure.workflow-record", "topic.workflow-record"],
    },
    "ai_voice_no_human": {
        "title": "换真人声线/真人存在感",
        "action": "先用真人配音（或真人出镜 3 秒）再发；AI 配音只做辅助，占位 TTS 的内容不发。",
        "models": [],
    },
}
PRESCRIPTION_ORDER = (
    "distribution_low",
    "packaging_low",
    "retention_low",
    "three_sec_rate_low",
    "two_sec_bounce_high",
    "no_real_demo",
    "ai_voice_no_human",
    "engagement_low",
    "follow_rate_low",
)


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        if default is not None:
            return default
        raise SystemExit(f"文件不存在：{p}")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"JSON 解析失败：{p}：{exc}")


def _num(raw, field):
    for key in METRIC_ALIASES[field]:
        if key in raw and raw[key] is not None:
            return raw[key]
    return None


def normalize_metrics(raw) -> dict:
    out = {}
    for field in METRIC_ALIASES:
        out[field] = _num(raw, field)
    for field in ("views", "likes", "comments", "shares", "favorites", "follows", "coins", "danmaku", "self_comments"):
        if isinstance(out.get(field), (int, float)) and not isinstance(out.get(field), bool):
            out[field] = int(out[field])
    for field in ("cover_ctr", "avg_view_ratio", "two_sec_bounce", "three_sec_rate", "complete_rate", "avg_view_time_sec"):
        if isinstance(out.get(field), (int, float)) and not isinstance(out.get(field), bool):
            out[field] = float(out[field])
    return out


def validate_review(review) -> list:
    errs = []
    if not isinstance(review, dict):
        return ["复盘文件必须是 JSON 对象"]
    if review.get("schema_version") != REVIEW_SCHEMA:
        errs.append(f"schema_version 必须是 {REVIEW_SCHEMA}")
    if not review.get("id"):
        errs.append("缺少 id")
    if not review.get("title"):
        errs.append("缺少 title")
    platforms = review.get("platforms")
    if not isinstance(platforms, dict) or not platforms:
        errs.append("platforms 必须是非空对象（平台 → 指标）")
        return errs
    for name, raw in platforms.items():
        if name not in PLATFORMS:
            errs.append(f"未知平台：{name}（支持 {', '.join(PLATFORMS)}）")
            continue
        if not isinstance(raw, dict):
            errs.append(f"{name} 的平台数据必须是对象")
            continue
        views = _num(raw, "views")
        if not isinstance(views, (int, float)) or isinstance(views, bool) or views < 0:
            errs.append(f"{name}.views 必须是 ≥0 的数字（还没有数据的平台不要写进 platforms）")
        for field in ("likes", "comments", "shares", "favorites", "follows", "self_comments", "coins", "danmaku"):
            val = _num(raw, field)
            if val is not None and (not isinstance(val, (int, float)) or isinstance(val, bool) or val < 0):
                errs.append(f"{name}.{field} 必须是非负数字")
        for field in ("cover_ctr", "avg_view_ratio", "two_sec_bounce", "three_sec_rate", "complete_rate"):
            val = _num(raw, field)
            if val is not None and (not isinstance(val, (int, float)) or isinstance(val, bool) or not (0 <= val <= 100)):
                errs.append(f"{name}.{field} 必须是 0–100 的百分比数字")
        avg_time = _num(raw, "avg_view_time_sec")
        if avg_time is not None and (not isinstance(avg_time, (int, float)) or isinstance(avg_time, bool) or avg_time < 0):
            errs.append(f"{name}.avg_view_time_sec 必须是非负数字（秒）")
    return errs


def resolve_benchmarks(benchmarks, platform) -> dict:
    merged = dict(benchmarks.get("defaults", {}))
    merged.update(benchmarks.get("platform_overrides", {}).get(platform, {}))
    return merged


def _ratio_score(value, target) -> float:
    if value is None or not target:
        return 0.0
    return round(max(0.0, min(100.0, value / (target * 2.0) * 100.0)), 1)


def _fmt_pct(value) -> str:
    return "—" if value is None else f"{value:.2f}%"


def _clean_title(title) -> str:
    return re.sub(r"\s+", "", str(title or ""))


def evaluate_platform(platform, raw, bench) -> dict:
    m = normalize_metrics(raw)
    views = m.get("views")
    findings = []
    gaps = []
    components = {}

    def add(stage, code, level, message, metric=None, value=None, target=None):
        findings.append(
            {
                "stage": stage,
                "code": code,
                "level": level,
                "message": message,
                "metric": metric,
                "value": value,
                "target": target,
            }
        )

    # 1) 分发
    floor = bench.get("distribution_floor", 500)
    if views is None:
        gaps.append("views 缺失，无法判断分发与转化率")
    elif views < floor * bench.get("distribution_severe_ratio", 0.2):
        add("distribution", "distribution_low", "critical", f"播放/阅读仅 {views}，远低于冷启动参考线 {floor}：基本没进流量池。", "views", views, floor)
    elif views < floor:
        add("distribution", "distribution_low", "warn", f"播放/阅读 {views}，低于冷启动参考线 {floor}：还在池边。", "views", views, floor)
    if views is not None and 0 < views < 100:
        gaps.append(f"小样本（views={views}）：互动率由个位数决定，只作方向参考。")

    rates = {}
    if isinstance(views, (int, float)) and views > 0:
        likes = m.get("likes")
        comments_raw = m.get("comments")
        self_comments = m.get("self_comments") or 0
        effective_comments = None
        if comments_raw is not None:
            effective_comments = max(0, int(comments_raw) - int(self_comments))
        shares = m.get("shares")
        favorites = m.get("favorites")
        follows = m.get("follows")
        for rate_name, field, _, _ in RATE_SPECS:
            val = effective_comments if field == "comments" else m.get(field)
            rates[rate_name] = round(val / views * 100, 2) if val is not None else None
        rates["follow_rate"] = round(follows / views * 100, 2) if follows is not None else None
        rates["engagement_rate"] = None
        present = [rates[r] for r, *_ in RATE_SPECS if rates.get(r) is not None]
        if present:
            rates["engagement_rate"] = round(
                ((effective_comments or 0) + (likes or 0) + (shares or 0) + (favorites or 0)) / views * 100, 2
            )
        if self_comments:
            rates["comments_effective"] = effective_comments
    else:
        for rate_name, *_ in RATE_SPECS:
            rates[rate_name] = None
        rates["follow_rate"] = None
        rates["engagement_rate"] = None

    # 2) 点击（包装）
    cover_ctr = m.get("cover_ctr")
    ctr_min = bench.get("cover_ctr_min", 4.0)
    if cover_ctr is None:
        gaps.append("cover_ctr 未提供：无法判断封面点击率（可在平台后台看曝光与点击率）。")
    else:
        components["packaging"] = _ratio_score(cover_ctr, ctr_min)
        if cover_ctr == 0:
            add("packaging", "cover_ctr_low", "critical", f"封面点击率 0%：封面/标题没有给出点击理由。", "cover_ctr", cover_ctr, ctr_min)
        elif cover_ctr < ctr_min * 0.5:
            add("packaging", "cover_ctr_low", "critical", f"封面点击率 {cover_ctr:.2f}%，低于参考线 {ctr_min}% 的一半。", "cover_ctr", cover_ctr, ctr_min)
        elif cover_ctr < ctr_min:
            add("packaging", "cover_ctr_low", "warn", f"封面点击率 {cover_ctr:.2f}%，低于参考线 {ctr_min}%。", "cover_ctr", cover_ctr, ctr_min)

    # 3) 停留（留存）
    avg_ratio = m.get("avg_view_ratio")
    complete_rate = m.get("complete_rate")
    three_sec_rate = m.get("three_sec_rate")
    avg_time = m.get("avg_view_time_sec")
    ret_min = bench.get("avg_view_ratio_min", 30.0)
    duration = raw.get("duration_sec") or (raw.get("video") or {}).get("duration_sec")
    if avg_ratio is None and avg_time is not None and isinstance(duration, (int, float)) and duration > 0:
        avg_ratio = round(avg_time / duration * 100.0, 2)
        m["avg_view_ratio"] = avg_ratio
        m["avg_view_ratio_derived"] = True
        gaps.append(f"avg_view_ratio 未直接提供：按 avg_view_time_sec {avg_time:g}s ÷ 时长 {duration:g}s 推算为 {avg_ratio:.2f}%。")
    if avg_ratio is not None:
        components["retention"] = _ratio_score(avg_ratio, ret_min)
        watched = f"，人均只看了约 {duration * avg_ratio / 100:.0f} 秒" if isinstance(duration, (int, float)) and duration > 0 else ""
        if avg_ratio < ret_min * 0.5:
            add("retention", "retention_low", "critical", f"平均播放占比 {avg_ratio:.2f}%，低于参考线 {ret_min}% 的一半{watched}。", "avg_view_ratio", avg_ratio, ret_min)
        elif avg_ratio < ret_min:
            add("retention", "retention_low", "warn", f"平均播放占比 {avg_ratio:.2f}%，低于参考线 {ret_min}%{watched}。", "avg_view_ratio", avg_ratio, ret_min)
    elif complete_rate is not None:
        comp_min = bench.get("complete_rate_min", 20.0)
        components["retention"] = _ratio_score(complete_rate, comp_min)
        if complete_rate < comp_min:
            add("retention", "retention_low", "warn", f"完播率 {complete_rate:.2f}%，低于参考线 {comp_min}%。", "complete_rate", complete_rate, comp_min)
    else:
        gaps.append("avg_view_ratio / complete_rate 未提供：无法判断停留层。")
    bounce = m.get("two_sec_bounce")
    bounce_max = bench.get("two_sec_bounce_max", 50.0)
    if bounce is not None:
        if bounce > bounce_max * 1.1:
            add("retention", "two_sec_bounce_high", "critical", f"2 秒跳出率 {bounce:.2f}%，明显高于参考上限 {bounce_max}%：封面/首帧与内容不匹配或开头太慢。", "two_sec_bounce", bounce, bounce_max)
        elif bounce > bounce_max:
            add("retention", "two_sec_bounce_high", "warn", f"2 秒跳出率 {bounce:.2f}%，高于参考上限 {bounce_max}%。", "two_sec_bounce", bounce, bounce_max)

    # 3a) 3 秒完播与两段漏斗
    three_min = bench.get("three_sec_rate_min", 50.0)
    funnel = None
    if three_sec_rate is not None:
        if three_sec_rate == 0:
            add("retention", "three_sec_rate_low", "critical", f"3 秒完播率 0%，低于参考线 {three_min}%：前 3 秒没人留下来；先修钩子/首帧/封面一致性，与总时长无关，不要先砍时长。", "three_sec_rate", three_sec_rate, three_min)
        elif three_sec_rate < three_min * 0.5:
            add("retention", "three_sec_rate_low", "critical", f"3 秒完播率 {three_sec_rate:.2f}%，低于参考线 {three_min}% 的一半：主要漏点在前 3 秒（钩子/首帧/封面一致性），与总时长无关，先修开头不要先砍时长。", "three_sec_rate", three_sec_rate, three_min)
        elif three_sec_rate < three_min:
            add("retention", "three_sec_rate_low", "warn", f"3 秒完播率 {three_sec_rate:.2f}%，低于参考线 {three_min}%：先修前 3 秒，不要先砍时长。", "three_sec_rate", three_sec_rate, three_min)
        if complete_rate is None:
            gaps.append("complete_rate 未提供：无法计算 3 秒后流失与 3 秒后条件完播。")
        else:
            drop_before = round(max(0.0, 100.0 - three_sec_rate), 2)
            drop_after = round(max(0.0, three_sec_rate - complete_rate), 2)
            conditional = round(complete_rate / three_sec_rate * 100.0, 2) if three_sec_rate > 0 else None
            if complete_rate > three_sec_rate:
                gaps.append(f"数据口径待核对：完播率 {complete_rate:.2f}% 高于 3 秒完播率 {three_sec_rate:.2f}%，3 秒后流失按 0 计。")
            funnel = {
                "three_sec_rate": round(three_sec_rate, 2),
                "complete_rate": round(complete_rate, 2),
                "conditional_completion": conditional,
                "per_100": {
                    "drop_before_3s": drop_before,
                    "drop_after_3s": drop_after,
                    "full_completion": round(complete_rate, 2),
                },
            }
    else:
        if platform in ("douyin", "weixin"):
            gaps.append("three_sec_rate 未提供：抖音/视频号请补 3 秒完播率，才能区分 3 秒前流失与 3 秒后流失。")
        if complete_rate is not None:
            gaps.append("three_sec_rate 未提供：无法计算 3 秒后条件完播。")

    # 4) 互动
    engagement_scores = []
    if rates.get("engagement_rate") is None and views and views > 0:
        gaps.append("互动指标未提供（likes/comments/shares/favorites）。")
    for rate_name, field, min_key, label in RATE_SPECS:
        val = rates.get(rate_name)
        threshold = bench.get(min_key, 1.0)
        if val is None:
            gaps.append(f"{field} 未提供：无法计算{label}。")
            continue
        engagement_scores.append(_ratio_score(val, threshold))
        code = RATE_CODE[rate_name]
        if val == 0:
            add("engagement", code, "critical", f"{label} 0%（参考线 {threshold}%）：没有产生任何{label[:2]}。", rate_name, val, threshold)
        elif val < threshold * 0.5:
            add("engagement", code, "critical", f"{label} {val:.2f}%，低于参考线 {threshold}% 的一半。", rate_name, val, threshold)
        elif val < threshold:
            add("engagement", code, "warn", f"{label} {val:.2f}%，低于参考线 {threshold}%。", rate_name, val, threshold)
    if engagement_scores:
        components["engagement"] = round(sum(engagement_scores) / len(engagement_scores), 1)

    # 5) 关注（转化）
    follow_rate = rates.get("follow_rate")
    follow_min = bench.get("follow_rate_min", 0.3)
    if follow_rate is None:
        gaps.append("follows 未提供：无法计算涨粉率。")
    else:
        components["conversion"] = _ratio_score(follow_rate, follow_min)
        if follow_rate == 0:
            add("conversion", "follow_rate_low", "critical", f"涨粉率 0%（参考线 {follow_min}%）：看完没有关注理由。", "follow_rate", follow_rate, follow_min)
        elif follow_rate < follow_min * 0.5:
            add("conversion", "follow_rate_low", "critical", f"涨粉率 {follow_rate:.2f}%，低于参考线 {follow_min}% 的一半。", "follow_rate", follow_rate, follow_min)
        elif follow_rate < follow_min:
            add("conversion", "follow_rate_low", "warn", f"涨粉率 {follow_rate:.2f}%，低于参考线 {follow_min}%。", "follow_rate", follow_rate, follow_min)

    # 平台总分
    num = sum(WEIGHTS[k] * components[k] for k in WEIGHTS if k in components)
    den = sum(WEIGHTS[k] for k in WEIGHTS if k in components)
    score = round(num / den, 1) if den else None
    return {
        "platform": platform,
        "label": PLATFORM_LABEL[platform],
        "title": raw.get("title") or "",
        "metrics": m,
        "rates": rates,
        "rates_effective": {
            "comments_effective": (max(0, int(m["comments"]) - int(m.get("self_comments") or 0)) if m.get("comments") is not None else None),
        },
        "components": components,
        "score": score,
        "funnel": funnel,
        "findings": findings,
        "gaps": gaps,
    }


def _check_title(title, scope, avoid_terms, out):
    t = _clean_title(title)
    if not t:
        return
    if len(t) > 24:
        out.append({"scope": scope, "code": "title_too_long", "level": "warn", "message": f"标题 {len(t)} 字（>24）：前 10 字必须放对象+结果，长标题在小屏被截断。"})
    if INTERNAL_LABEL_RE.search(t):
        out.append({"scope": scope, "code": "title_internal_label", "level": "warn", "message": "标题含栏目编号/栏目名（第 N 期、·xx 01）：占用黄金位，新观众看不懂。"})
    for term in avoid_terms:
        if term and term in t:
            out.append({"scope": scope, "code": "title_avoid_term", "level": "warn", "message": f"标题含需避免的旧品牌/内部词「{term}」，会削弱统一品牌或浪费黄金位。"})
    has_number = bool(re.search(r"\d", t))
    if not has_number:
        out.append({"scope": scope, "code": "title_no_number", "level": "warn", "message": "标题没有数字或具体结果，点击理由弱：把「5 个真能用 / 3 类别碰 / 省 2 小时」写进去。"})
    if any(w in t for w in GENERIC_WORDS) and not re.search(r"\d+\s*(个|类|种|步|条|招|分钟|小时|天|%)", t):
        out.append({"scope": scope, "code": "title_generic_word", "level": "warn", "message": "标题用了「盘点/合集/指南」类泛词，没有具体结果数字：换成对比或具体结论。"})
    hype = [w for w in HYPE_WORDS if w in t]
    if hype and not has_number:
        out.append({"scope": scope, "code": "title_hype_word", "level": "warn", "message": f"标题堆了热词「{'、'.join(hype)}」却没有具体结果/数字，像标题党。"})


def content_checks(review, platform_results, bench):
    video = review.get("video") if isinstance(review.get("video"), dict) else {}
    out = []
    seen_titles = set()
    avoid_terms = [str(x) for x in (review.get("avoid_in_title") or []) if x]
    top_title = review.get("title")
    if top_title:
        _check_title(top_title, "全片主标题", avoid_terms, out)
        seen_titles.add(_clean_title(top_title))
    for p, res in platform_results.items():
        t = res.get("title")
        if t and _clean_title(t) not in seen_titles:
            _check_title(t, f"{res['label']}标题", avoid_terms, out)
            seen_titles.add(_clean_title(t))

    hook = video.get("hook_text")
    if hook:
        h = re.sub(r"\s+", "", str(hook))
        if GREETING_RE.search(h):
            out.append({"scope": "前 3 秒钩子", "code": "hook_greeting", "level": "warn", "message": "开头是「大家好/我是/今天聊聊」式寒暄，3 秒内没有结果或冲突。"})
        if len(h) > 60:
            out.append({"scope": "前 3 秒钩子", "code": "hook_too_long", "level": "warn", "message": f"钩子文本 {len(h)} 字偏长：3 秒内只能说清一个结果或冲突。"})

    if video.get("has_real_demo") is False:
        out.append({"scope": "证据", "code": "no_real_demo", "level": "warn", "message": "没有一手实测（录屏/账单/报错/前后对比）：资讯综述冒充「实测」会同时损失完播与信任。"})
    if video.get("has_human_presence") is False and video.get("ai_voice") is True:
        out.append({"scope": "人味", "code": "ai_voice_no_human", "level": "warn", "message": "AI 配音 + 无真人出镜：冷启动阶段缺少信任与人味，先用真人声线/真人 3 秒再发。"})
    if video.get("has_interaction_cta") is False:
        out.append({"scope": "互动设计", "code": "no_interaction_cta", "level": "warn", "message": "结尾没有可回答的问题/二选一/站队：评论与分享缺少触发点。"})
    if video.get("has_pinned_comment") is False:
        out.append({"scope": "互动设计", "code": "no_pinned_comment", "level": "warn", "message": "缺置顶评论（清单/提示词/下期预告）：浪费可收藏、可讨论的二次触达位。"})
    return out


def diagnose(review, benchmarks, models_doc) -> dict:
    errs = validate_review(review)
    if errs:
        raise ValueError("；".join(errs))
    model_index = {m["id"]: m for m in models_doc.get("models", []) if isinstance(m, dict) and m.get("id")}
    platform_results = {}
    for p, raw in review["platforms"].items():
        bench = resolve_benchmarks(benchmarks, p)
        platform_results[p] = evaluate_platform(p, raw, bench)

    c_findings = content_checks(review, platform_results, benchmarks)

    # 汇总各维度得分（跨平台平均，缺项不参与）
    dim_values = {}
    for dim in WEIGHTS:
        vals = [r["components"][dim] for r in platform_results.values() if dim in r["components"]]
        if vals:
            dim_values[dim] = round(sum(vals) / len(vals), 1)
    num = sum(WEIGHTS[d] * v for d, v in dim_values.items())
    den = sum(WEIGHTS[d] for d in dim_values)
    overall = round(num / den, 1) if den else 0.0
    if overall >= 70:
        verdict = ("可放大", "结构成立：复制结构做系列，别一次改多个变量。")
    elif overall >= 45:
        verdict = ("可迭代", "只修最弱的一层，再测 1–2 条；不要同时换题、换风格、换包装。")
    else:
        verdict = ("需重做", "至少两项重来（选题 × 内容质量 × 包装 × 钩子）：保留 4–5 分钟也可以，先把内容和证据做到值得看完。")

    # 问题代码 → 处方
    codes = {f["code"] for r in platform_results.values() for f in r["findings"]}
    content_codes = {f["code"] for f in c_findings}
    needed = set()
    if "distribution_low" in codes:
        needed.add("distribution_low")
    packaging_codes = {"cover_ctr_low", "title_too_long", "title_internal_label", "title_avoid_term", "title_no_number", "title_generic_word", "title_hype_word"}
    if codes & packaging_codes or content_codes & packaging_codes:
        needed.add("packaging_low")
    if "retention_low" in codes or content_codes & {"hook_greeting", "hook_too_long"}:
        needed.add("retention_low")
    if "three_sec_rate_low" in codes:
        needed.add("three_sec_rate_low")
    if "two_sec_bounce_high" in codes:
        needed.add("two_sec_bounce_high")
    if codes & {"like_rate_low", "comment_rate_low", "share_rate_low", "fav_rate_low"} or content_codes & {"no_interaction_cta", "no_pinned_comment"}:
        needed.add("engagement_low")
    if "follow_rate_low" in codes:
        needed.add("follow_rate_low")
    if "no_real_demo" in content_codes:
        needed.add("no_real_demo")
    if "ai_voice_no_human" in content_codes:
        needed.add("ai_voice_no_human")
    if not needed and overall < 70:
        needed.add("engagement_low")

    prescriptions = []
    for key in PRESCRIPTION_ORDER:
        if key not in needed:
            continue
        spec = PRESCRIPTIONS[key]
        models = []
        for mid in spec["models"]:
            m = model_index.get(mid)
            if not m:
                continue
            models.append(
                {
                    "id": mid,
                    "name": m.get("name", ""),
                    "confidence": m.get("confidence", "seed"),
                    "evidence_count": m.get("evidence_count", 0),
                    "distinct_creators": m.get("distinct_creators", 0),
                }
            )
        prescriptions.append(
            {
                "key": key,
                "title": spec["title"],
                "action": spec["action"],
                "models": models,
            }
        )

    # 主要漏点排序：按 stage 顺序取每个平台最严重的 finding
    all_findings = []
    for p, r in platform_results.items():
        for f in r["findings"]:
            all_findings.append({**f, "platform": p, "platform_label": r["label"]})
    level_rank = {"critical": 0, "warn": 1}
    all_findings.sort(key=lambda f: (level_rank.get(f["level"], 2), STAGE_ORDER.index(f["stage"])))
    primary_leaks = all_findings[:6]

    if "packaging_low" in needed:
        next_experiment = "下一条只改一个变量：同题重做，换结果型封面 + ≤18 字数字标题，对比封面点击率与平均播放占比。"
    elif "three_sec_rate_low" in needed:
        next_experiment = "下一条只改一个变量：保持总时长不变，重做前 3 秒（第 0 帧给最终结果/最强对比 + 第一句 3 秒内给结果/冲突 + 封面首帧同一承诺），对比 3 秒完播率与 3 秒后条件完播；不要先砍时长。"
    elif "retention_low" in needed:
        next_experiment = "下一条只改一个变量：同一选题保持时长，0–3 秒先给结果/冲突，补一段真演示或硬证据，对比平均播放占比。"
    elif "engagement_low" in needed:
        next_experiment = "下一条只改一个变量：结尾加一个二选一/站队问题 + 置顶清单，对比评论率与收藏率。"
    else:
        next_experiment = "保持结构做系列，只微调最弱一项，连续 3 条看趋势。"

    result = {
        "schema_version": DIAG_SCHEMA,
        "review_id": review.get("id"),
        "title": review.get("title"),
        "benchmarks_version": benchmarks.get("version", "?"),
        "benchmarks_note": benchmarks.get("note", ""),
        "overall": {"score": overall, "label": verdict[0], "advice": verdict[1]},
        "dimension_scores": dim_values,
        "platforms": platform_results,
        "primary_leaks": primary_leaks,
        "content_findings": c_findings,
        "prescriptions": prescriptions,
        "next_experiment": next_experiment,
    }
    return result


def render_markdown(result, review=None) -> str:
    lines = []
    lines.append(f"# 复盘诊断 · {result.get('title', '')}")
    lines.append("")
    lines.append(f"- 复盘 ID：{result.get('review_id', '')}")
    lines.append(f"- 诊断工具：viral-lab `scripts/diagnose.py`（schema {result['schema_version']}，阈值版本 {result['benchmarks_version']}）")
    overall = result["overall"]
    lines.append(f"- **结论：{overall['label']}（{overall['score']}/100）** — {overall['advice']}")
    if result.get("dimension_scores"):
        dim_label = {"packaging": "包装", "retention": "停留", "engagement": "互动", "conversion": "关注"}
        bits = " · ".join(f"{dim_label[k]} {v}" for k, v in result["dimension_scores"].items())
        lines.append(f"- 分项得分：{bits}")
    if review and isinstance(review.get("account"), dict):
        acc = review["account"]
        bits = []
        for k, label in (("followers", "粉丝"), ("history_median_views", "近 10 条中位播放"), ("notes", "背景")):
            if acc.get(k) not in (None, ""):
                bits.append(f"{label}：{acc[k]}")
        if bits:
            lines.append("- 账号背景：" + "；".join(bits))
    lines.append("")
    lines.append("> 阈值是内部经验值，不是平台官方标准；只用于定位漏点，最终用自己账号近 10 条中位数校准。小样本（<100 播放）的比率只作方向参考。")
    lines.append("")

    lines.append("## 一、平台数据与漏斗")
    lines.append("")
    lines.append("| 平台 | 播放/阅读 | 点赞率 | 评论率 | 转发率 | 收藏率 | 涨粉率 | 封面点击率 | 3 秒完播 | 完播率 | 平均播放占比 | 2 秒跳出 | 平台分 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for p, r in result["platforms"].items():
        m, rates = r["metrics"], r["rates"]
        views = "—" if m.get("views") is None else str(m["views"])
        def cell(key):
            v = rates.get(key)
            return "—" if v is None else f"{v:.2f}%"
        cover = "—" if m.get("cover_ctr") is None else f"{m['cover_ctr']:.2f}%"
        avg = "—" if m.get("avg_view_ratio") is None else f"{m['avg_view_ratio']:.2f}%"
        bounce = "—" if m.get("two_sec_bounce") is None else f"{m['two_sec_bounce']:.2f}%"
        three = "—" if m.get("three_sec_rate") is None else f"{m['three_sec_rate']:.2f}%"
        comp = "—" if m.get("complete_rate") is None else f"{m['complete_rate']:.2f}%"
        score = "—" if r.get("score") is None else f"{r['score']}"
        lines.append(f"| {r['label']} | {views} | {cell('like_rate')} | {cell('comment_rate')} | {cell('share_rate')} | {cell('fav_rate')} | {cell('follow_rate')} | {cover} | {three} | {comp} | {avg} | {bounce} | {score} |")
    lines.append("")
    for p, r in result["platforms"].items():
        if r["title"]:
            lines.append(f"- {r['label']}标题：{r['title']}")
    for p, r in result["platforms"].items():
        fn = r.get("funnel")
        if fn:
            per = fn["per_100"]
            cond = "—" if fn.get("conditional_completion") is None else f"{fn['conditional_completion']:.2f}%"
            lines.append(f"- {r['label']}每 100 次播放：3 秒前流失 {per['drop_before_3s']:.2f} · 3 秒后流失 {per['drop_after_3s']:.2f} · 看完 {per['full_completion']:.2f}；3 秒后条件完播 {cond}（完播率 ÷ 3 秒完播率）。3 秒完播低先修前 3 秒，不要先砍时长。")
    lines.append("")

    lines.append("## 二、主要漏点（按严重度与漏斗顺序）")
    lines.append("")
    if result["primary_leaks"]:
        for f in result["primary_leaks"]:
            tag = "严重" if f["level"] == "critical" else "警告"
            lines.append(f"- [{tag}][{f['platform_label']}·{STAGE_LABEL[f['stage']]}] {f['message']}")
    else:
        lines.append("- 未发现低于参考线的漏点（仍要看数据缺口）。")
    lines.append("")

    lines.append("## 三、包装与内容自检")
    lines.append("")
    if result["content_findings"]:
        for f in result["content_findings"]:
            lines.append(f"- [{f['scope']}] {f['message']}")
    else:
        lines.append("- 未发现标题/钩子/证据类问题（自检字段未填或都通过）。")
    lines.append("")

    lines.append("## 四、处方（下一轮只验证 1–2 个）")
    lines.append("")
    for i, p in enumerate(result["prescriptions"], 1):
        lines.append(f"### {i}. {p['title']}")
        lines.append("")
        lines.append(p["action"])
        if p["models"]:
            lines.append("")
            lines.append("对应模型（来自模型库，置信度按证据数）：")
            for m in p["models"]:
                lines.append(f"- `{m['id']}` {m['name']}（{m['confidence']}，{m['distinct_creators']} 位创作者 / {m['evidence_count']} 条证据）")
        lines.append("")
    lines.append(f"**下一条实验：** {result['next_experiment']}")
    lines.append("")

    gaps = []
    for r in result["platforms"].values():
        for g in r["gaps"]:
            gaps.append(f"{r['label']}：{g}")
    lines.append("## 五、数据缺口")
    lines.append("")
    if gaps:
        for g in gaps:
            lines.append(f"- {g}")
    else:
        lines.append("- 无。")
    lines.append("")
    lines.append(f"阈值说明：{result.get('benchmarks_note', '')}")
    lines.append("")
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="diagnose.py",
        description="自有视频复盘诊断：五层漏斗定位漏点并映射到已验证模型处方",
    )
    parser.add_argument("review", help="复盘数据 JSON（schema_version=viral-postmortem.v1）")
    parser.add_argument("--out", default="", help="Markdown 报告输出路径")
    parser.add_argument("--json", action="store_true", help="输出结构化 JSON 而不是 Markdown")
    parser.add_argument("--benchmarks", default=str(DEFAULT_BENCHMARKS))
    parser.add_argument("--models", default=str(DEFAULT_MODELS))
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    review = load_json(args.review)
    errs = validate_review(review)
    if errs:
        print("复盘文件校验失败：", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 2
    benchmarks = load_json(args.benchmarks)
    if benchmarks.get("schema_version") != "viral-benchmarks.v1":
        print(f"基准库 schema 不符：{args.benchmarks}", file=sys.stderr)
        return 2
    models_doc = load_json(args.models)
    result = diagnose(review, benchmarks, models_doc)
    if args.json:
        payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.out:
            out = Path(args.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(payload, encoding="utf-8")
            print(f"WROTE {out}")
        else:
            print(payload, end="")
        return 0
    md = render_markdown(result, review)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")
        print(f"WROTE {out}")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
