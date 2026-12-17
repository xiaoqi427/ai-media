#!/usr/bin/env python3
"""AI 导演自动审片（只读、确定性、无第三方依赖）。

读取时间轴（如 broll.json）、导演计划（director-plan.json）、ffmpeg signalstats 文本与字幕组件源码，
输出五维评分卡、blockers / warnings 与 PASS / NEEDS_WORK 判定。

退出码：0 PASS；1 NEEDS_WORK；2 输入非法。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VERSION = "1.0.0"

# 可见动作动词：beat 的 visibleAction 必须至少命中一个，否则视为“只有 UI/文字，没有表演”
ACTION_VERBS = [
    "拍", "摔", "砸", "推", "拉", "抢", "躲", "塞", "撕", "踩", "踢", "跳", "转身", "翻", "瞪",
    "盯", "愣", "抖", "喷", "吐", "举", "掏", "甩", "瘫", "趴", "钻", "贴", "拽", "扯", "倒",
    "撞", "捂", "指", "敲", "摸", "拿", "端", "泼", "吹", "瞟", "撇嘴", "皱眉", "耸肩", "摊手",
    "点头", "摇头", "低头", "抬头", "冲", "跑", "追", "拦", "抱", "打", "按下", "按在", "关", "开门", "关门",
    "滑", "滚", "掉", "飞", "弹起", "震", "晃", "熄", "亮", "冻结", "定格", "放大",
    "缩小", "歪", "裂", "碎", "弯", "鼓", "漏", "洒", "冒", "燃", "偷", "藏", "蹲", "站起", "坐下",
    "递", "接", "抓起", "伸手", "眨眼", "冒汗", "凑近", "探", "埋", "升", "降", "抽", "挥",
    "拖", "按在", "砸在", "弹起", "滑落", "翻成", "翻面",
]

# 只有这些词、没有动作动词的 beat 属于“念稿/UI 演示”
UI_ONLY_HINTS = ["聊天框", "聊天气泡", "面板", "弹窗", "字幕", "标题", "文字", "界面", "UI", "屏幕显示", "播放", "素材", "B-roll", "b-roll", "PPT", "代码窗口"]
GAG_TYPES = {"physical", "prop", "visual", "situational", "verbal", "sfx"}


def fail_input(message: str) -> int:
    print(json.dumps({"tool": "ai-director/director_review", "error": message}, ensure_ascii=False))
    return 2


def load_json(path: str, label: str):
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"{label} 不存在: {path}")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} 不是合法 JSON: {exc}") from exc


def parse_signal(path: str):
    """解析 ffmpeg metadata=print 的 pts_time / YAVG 序列，返回 [(t, yavg), ...]."""
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    samples = []
    cur_t = None
    for line in text.splitlines():
        line = line.strip()
        m = re.search(r"pts_time:([-0-9.]+)", line)
        if m:
            try:
                cur_t = float(m.group(1))
            except ValueError:
                cur_t = None
            continue
        m = re.search(r"lavfi\.signalstats\.YAVG=([-0-9.]+)", line)
        if m and cur_t is not None:
            try:
                samples.append((cur_t, float(m.group(1))))
            except ValueError:
                pass
            cur_t = None
    return samples


def analyze_signal(samples, fps):
    if len(samples) < 2:
        return None
    deltas = []
    for i in range(1, len(samples)):
        t, y = samples[i]
        _, prev = samples[i - 1]
        deltas.append({"t": round(t, 2), "from": round(prev, 2), "to": round(y, 2), "delta": round(abs(y - prev), 2)})
    abs_deltas = [d["delta"] for d in deltas]
    top = sorted(deltas, key=lambda d: d["delta"], reverse=True)[:5]
    return {
        "samples": len(samples),
        "fps": fps,
        "jumps_ge_8": sum(1 for d in abs_deltas if d >= 8),
        "jumps_ge_15": sum(1 for d in abs_deltas if d >= 15),
        "max_jump": round(max(abs_deltas), 2) if abs_deltas else 0.0,
        "top_jumps": top,
    }


def analyze_timeline(timeline):
    scenes = timeline.get("scenes") or []
    cues = timeline.get("cues") or []
    if not isinstance(scenes, list) or not isinstance(cues, list):
        raise ValueError("timeline 需要 scenes 与 cues 数组")
    fps = 30.0
    comp = timeline.get("composition") if isinstance(timeline.get("composition"), dict) else {}
    if comp.get("fps"):
        try:
            fps = float(comp["fps"])
        except (TypeError, ValueError):
            pass
    elif timeline.get("fps"):
        try:
            fps = float(timeline["fps"])
        except (TypeError, ValueError):
            pass

    cues_by_scene = {}
    for c in cues:
        if not isinstance(c, dict):
            continue
        cues_by_scene.setdefault(c.get("scene"), []).append(c)

    scene_ids = []
    for s in scenes:
        if isinstance(s, dict) and s.get("id") is not None:
            scene_ids.append(s["id"])
    for sid in cues_by_scene:
        if sid not in scene_ids:
            scene_ids.append(sid)

    printable = 0
    chats = 0
    actions = 0
    action_frames = 0
    hold_gaps = []
    hold_gap_details = []
    chat_separated_gaps = 0
    spans = []
    long_spans = []
    shot_values = []
    cue_shots = (timeline.get("broll") or {}).get("cueShots") if isinstance(timeline.get("broll"), dict) else None
    if isinstance(cue_shots, dict):
        shot_values = list(cue_shots.values())

    for sid in scene_ids:
        sc = sorted(cues_by_scene.get(sid, []), key=lambda c: (int(c.get("startFrame", 0)), int(c.get("id", 0)) if str(c.get("id", "")).isdigit() else 0))
        scene_meta = next((s for s in scenes if isinstance(s, dict) and s.get("id") == sid), {}) or {}
        prev_end = None
        chat_pending = False
        first_printable_seen = False
        for c in sc:
            kind = c.get("kind")
            text = (c.get("text") or "").strip()
            st = int(c.get("startFrame", 0) or 0)
            en = int(c.get("endFrame", st) or st)
            if kind == "chat":
                chats += 1
                prev_end = None
                chat_pending = True
                continue
            if kind == "action":
                actions += 1
                action_frames += max(0, en - st)
                continue
            if not text:
                continue
            printable += 1
            if prev_end is not None and st > prev_end:
                gap = st - prev_end
                hold_gaps.append(gap)
                hold_gap_details.append({"scene": sid, "gapFrames": gap, "fromFrame": prev_end, "toFrame": st, "seconds": round(gap / fps, 2)})
            elif chat_pending and first_printable_seen:
                chat_separated_gaps += 1
            chat_pending = False
            first_printable_seen = True
            prev_end = max(en, prev_end or en)

        # 镜头跨度：按 cue 起止与场次末尾计算
        if sc:
            for i, c in enumerate(sc):
                st = int(c.get("startFrame", 0) or 0)
                nx = int(sc[i + 1].get("startFrame", st) or st) if i + 1 < len(sc) else int(scene_meta.get("endFrame", c.get("endFrame", st)) or c.get("endFrame", st))
                span = max(0, nx - st)
                if span > 0:
                    spans.append(span)
                    if span / fps > 8.0:
                        long_spans.append({"scene": sid, "startFrame": st, "seconds": round(span / fps, 2)})

    if not shot_values:
        shot_values = [c.get("focus") for c in cues if isinstance(c, dict) and c.get("focus")]
    distinct_shots = sorted({str(v) for v in shot_values if v})
    labels = [str(c.get("label", "")) for c in cues if isinstance(c, dict) and c.get("text")]
    return {
        "fps": fps,
        "printableCues": printable,
        "chatCues": chats,
        "actionCues": actions,
        "actionFrames": action_frames,
        "holdGaps": hold_gaps,
        "holdGapCount": len(hold_gaps),
        "holdGapFrames": int(sum(hold_gaps)),
        "holdGapSeconds": round(sum(hold_gaps) / fps, 2),
        "maxHoldGapFrames": max(hold_gaps) if hold_gaps else 0,
        "topHoldGaps": sorted(hold_gap_details, key=lambda d: d["gapFrames"], reverse=True)[:5],
        "chatSeparatedGaps": chat_separated_gaps,
        "avgSpanSeconds": round((sum(spans) / len(spans)) / fps, 2) if spans else 0.0,
        "longSpans": long_spans,
        "longSpanCount": len(long_spans),
        "distinctShots": distinct_shots,
        "cueCount": len(cues),
        "sceneCount": len(scene_ids),
        "printableTextSamples": len(labels),
    }


def has_action(text: str) -> bool:
    if not text or not text.strip():
        return False
    return any(v in text for v in ACTION_VERBS)


def analyze_plan(plan, stage, genre):
    blockers = []
    warnings = []
    metrics = {
        "beats": 0, "durationSeconds": 0.0, "gags": 0, "gagsPerMinute": 0.0,
        "distinctGagTypes": 0, "actionableBeats": 0, "nonActionBeats": [],
        "reactionRatio": 0.0, "soundRatio": 0.0, "voiceSource": "missing",
        "characterCount": 0, "multiFaceCharacters": [],
    }
    if plan is None:
        if stage == "final":
            blockers.append("终审缺少导演计划（director-plan.json）：无法核对动作、笑点与配音来源")
        else:
            warnings.append("未提供导演计划（director-plan.json）：动作、笑点、反应拍与配音按 0 分计")
        return {
            "blockers": blockers, "warnings": warnings, "metrics": metrics,
            "scores": {"visual": 0.0, "voice": 0.0, "cast": 0.0, "reaction": 0.0, "sound": 0.0},
        }

    beats = plan.get("beats") if isinstance(plan.get("beats"), list) else []
    metrics["beats"] = len(beats)
    durations = []
    for b in beats:
        if not isinstance(b, dict):
            continue
        try:
            sec = float(b.get("seconds", 0) or 0)
        except (TypeError, ValueError):
            sec = 0.0
        durations.append(sec)
    total = sum(durations)
    if total <= 0:
        try:
            total = float(plan.get("durationSeconds", 0) or 0)
        except (TypeError, ValueError):
            total = 0.0
    if total <= 0 and beats:
        total = float(len(beats)) * 10.0
    metrics["durationSeconds"] = round(total, 2)

    gags = 0
    gag_types = set()
    actionable = 0
    non_action = []
    with_reaction = 0
    with_sound = 0
    for i, b in enumerate(beats):
        if not isinstance(b, dict):
            continue
        bid = str(b.get("id") or f"beat{i + 1}")
        va = str(b.get("visibleAction") or "").strip()
        if has_action(va):
            actionable += 1
        else:
            hint = "空" if not va else "仅含 UI/文字、无可见动作动词"
            non_action.append({"id": bid, "visibleAction": va[:80], "problem": hint})
        gag = str(b.get("gag") or "").strip()
        if gag:
            gags += 1
            gt = str(b.get("gagType") or "").strip().lower()
            if gt:
                gag_types.add(gt)
        if str(b.get("reaction") or "").strip():
            with_reaction += 1
        if str(b.get("sound") or "").strip():
            with_sound += 1

    n = max(1, len(beats))
    gags_per_min = (gags / (total / 60.0)) if total > 0 else 0.0
    metrics.update({
        "gags": gags,
        "gagsPerMinute": round(gags_per_min, 2),
        "distinctGagTypes": len(gag_types),
        "gagTypes": sorted(gag_types),
        "actionableBeats": actionable,
        "nonActionBeats": non_action,
        "reactionRatio": round(with_reaction / n, 2),
        "soundRatio": round(with_sound / n, 2),
    })

    if beats and non_action and genre == "comedy":
        ids = ", ".join(x["id"] for x in non_action[:5])
        blockers.append(f"视觉动作不合格：{len(non_action)} 个 beat 没有可执行动作（{ids}）——UI/文字/播素材不算动作搞怪")
    elif beats and non_action:
        warnings.append(f"{len(non_action)} 个 beat 的 visibleAction 缺少可执行动作动词")

    if genre == "comedy" and beats:
        if gags < 3:
            blockers.append(f"笑点不足：全片只有 {gags} 个笑点（至少 3 个）")
        if gags_per_min < 1.5:
            blockers.append(f"笑点密度不足：{gags_per_min:.2f} 个/分钟（门槛 ≥1.5，约每 10–15 秒 1 个）")
        if total >= 45 and len(gag_types) < 3:
            blockers.append(f"笑点类型单一：只有 {len(gag_types)} 类（片长 ≥45s 至少 3 类，避免全片一个套路）")
        if with_reaction / n < 0.5:
            blockers.append(f"反应拍不足：仅 {with_reaction}/{n} 个 beat 有 reaction（门槛 ≥50%）")
        if with_sound / n < 0.5:
            warnings.append(f"声音设计偏薄：仅 {with_sound}/{n} 个 beat 写了 sound")

    voice_obj = plan.get("voice") if isinstance(plan.get("voice"), dict) else {}
    raw_source = str(voice_obj.get("source") or "").strip().lower()
    if raw_source in ("human_recording", "human", "local", "owner_recording"):
        voice_source, voice_score = "human_recording", 15.0
    elif raw_source in ("licensed_actor", "licensed_voice", "actor"):
        voice_source, voice_score = "licensed_actor", 13.0
    elif raw_source in ("ai_placeholder", "ai", "tts", "edge", "edge_tts"):
        voice_source, voice_score = "ai_placeholder", 4.0
    else:
        voice_source, voice_score = "missing", 0.0
    metrics["voiceSource"] = voice_source
    if stage == "final" and voice_source == "ai_placeholder":
        blockers.append("终审配音仍是 AI 占位：喜剧依赖真人表演，需 Owner 真人录音或同意的授权配音；不得伪装真人")
    elif stage == "final" and voice_source == "missing":
        blockers.append("终审缺少配音来源（voice.source）")
    elif stage == "draft" and voice_source == "ai_placeholder":
        warnings.append("当前配音为 AI 占位：仅可作 animatic；终审前必须换真人录音/授权配音，画面保留 AI 占位角标")

    chars = plan.get("characters") if isinstance(plan.get("characters"), list) else []
    faces = {}
    for ch in chars:
        if not isinstance(ch, dict):
            continue
        name = str(ch.get("name") or "").strip()
        clip = str(ch.get("actorClip") or "").strip()
        if name:
            faces.setdefault(name, set())
            if clip:
                faces[name].add(clip)
    multi = []
    for name, clips in faces.items():
        if len(clips) > 1:
            multi.append({"name": name, "actorClips": sorted(clips)})
    metrics["characterCount"] = len(faces)
    metrics["multiFaceCharacters"] = multi
    if multi:
        blockers.append("选角不一致：同一角色绑定了多张演员素材脸（" + "、".join(m["name"] for m in multi) + "）")
    if not chars:
        warnings.append("导演计划未列 characters 选角表")

    visual = 0.0
    if beats:
        action_ratio = actionable / n
        visual = round(min(25.0, 10.0 * action_ratio + min(10.0, gags_per_min * 3.0) + min(5.0, float(len(gag_types)))), 2)
    cast = 10.0 if (chars and not multi) else (6.0 if chars else 0.0)
    return {
        "blockers": blockers,
        "warnings": warnings,
        "metrics": metrics,
        "scores": {
            "visual": visual,
            "voice": voice_score,
            "cast": cast,
            "reaction": round(with_reaction / n, 2),
            "sound": round(with_sound / n, 2),
        },
    }


def analyze_subtitle_source(path: str):
    if not path:
        return {"provided": False, "hasHold": None, "readable": True}
    p = Path(path)
    if not p.is_file():
        return {"provided": True, "hasHold": None, "readable": False}
    text = p.read_text(encoding="utf-8", errors="ignore")
    has_hold = ("subtitleCueAt" in text) or ("holdPrevious" in text) or ("hold_prev" in text)
    return {"provided": True, "hasHold": has_hold, "readable": True}


def review(args):
    blockers = []
    warnings = []
    timeline = load_json(args.timeline, "timeline")
    tl = analyze_timeline(timeline)

    # ---- 字幕稳定 ----
    subtitle_block = []
    subtitle_score = 20.0
    src_info = analyze_subtitle_source(args.subtitle_source)
    if tl["printableCues"] == 0:
        subtitle_score = 0.0
        subtitle_block.append("时间轴没有可读字幕 cue")
    elif args.subtitle_mode == "strict":
        if tl["holdGapCount"] > 0:
            subtitle_score = 6.0
            subtitle_block.append(
                f"字幕会在 cue 空档整条消失：{tl['holdGapCount']} 处空档共 {tl['holdGapFrames']} 帧（最长 {tl['maxHoldGapFrames']} 帧）"
            )
    else:
        if src_info["provided"]:
            if not src_info["readable"]:
                subtitle_score = 16.0
                warnings.append("无法读取 --subtitle-source，续显实现未核对")
            elif not src_info["hasHold"]:
                subtitle_score = 8.0
                subtitle_block.append("字幕组件源码未发现续显实现（subtitleCueAt / holdPrevious）：空档与 action cue 会让字幕条消失")
    subtitle_metrics = {
        "policy": args.subtitle_mode,
        "sourceProvided": src_info["provided"],
        "sourceReadable": src_info["readable"],
        "sourceHasHold": src_info["hasHold"],
        "holdGapCount": tl["holdGapCount"],
        "holdGapFrames": tl["holdGapFrames"],
        "maxHoldGapFrames": tl["maxHoldGapFrames"],
        "actionCueCount": tl["actionCues"],
        "actionCueFrames": tl["actionFrames"],
        "chatSeparatedGaps": tl["chatSeparatedGaps"],
        "printableCues": tl["printableCues"],
        "topHoldGaps": tl["topHoldGaps"],
    }
    blockers.extend(subtitle_block)

    # ---- 亮度稳定 ----
    luma_metrics = None
    luma_score = 12.0
    if args.signal:
        if not Path(args.signal).is_file():
            raise FileNotFoundError(f"signal 不存在: {args.signal}")
        samples = parse_signal(args.signal)
        luma_metrics = analyze_signal(samples, tl["fps"])
        if luma_metrics is None:
            warnings.append("signalstats 文件样本不足，无法计算亮度跳变")
            if args.stage == "final":
                blockers.append("终审缺少有效亮度信号分析")
        elif luma_metrics["jumps_ge_15"] > 2 or luma_metrics["max_jump"] >= 25:
            luma_score = 0.0
            top = luma_metrics["top_jumps"][0] if luma_metrics["top_jumps"] else {}
            blockers.append(
                f"亮度跳变会引发闪烁感：ΔY≥15 有 {luma_metrics['jumps_ge_15']} 次、≥8 有 {luma_metrics['jumps_ge_8']} 次，最大 Δ{luma_metrics['max_jump']} @ {top.get('t', '?')}s（硬切素材需亮度匹配/溶解）"
            )
        elif luma_metrics["jumps_ge_15"] >= 1:
            luma_score = 10.0
            warnings.append(f"亮度有 {luma_metrics['jumps_ge_15']} 次 ≥15 跳变，最大 Δ{luma_metrics['max_jump']}，建议压到 0")
        elif luma_metrics["jumps_ge_8"] > 2:
            luma_score = 16.0
            warnings.append(f"亮度有 {luma_metrics['jumps_ge_8']} 次 ≥8 跳变，建议做曝光匹配")
        else:
            luma_score = 20.0
    else:
        if args.stage == "final":
            blockers.append("终审缺少亮度信号（--signal）：需用 signalstats 验证无硬切亮度跳变")
        else:
            warnings.append("未提供 signalstats 亮度信号（--signal），亮度按 12/20 计")

    # ---- 导演计划 ----
    plan = load_json(args.plan, "plan") if args.plan else None
    pa = analyze_plan(plan, args.stage, args.genre)
    blockers.extend(pa["blockers"])
    warnings.extend(pa["warnings"])

    # ---- 节奏 ----
    rhythm_score = 0.0
    if tl["avgSpanSeconds"] <= 0:
        rhythm_score = 0.0
        if tl["cueCount"] > 0:
            warnings.append("时间轴 cue 缺少有效起止帧，无法评估镜头跨度")
    else:
        if 1.5 <= tl["avgSpanSeconds"] <= 6.0 and tl["longSpanCount"] == 0:
            pacing = 2.0
        elif 1.0 <= tl["avgSpanSeconds"] <= 8.0 and tl["longSpanCount"] <= 1:
            pacing = 1.0
        else:
            pacing = 0.0
        rhythm_score = round((pa["scores"]["reaction"] * 4.0) + (pa["scores"]["sound"] * 4.0) + pacing, 2)
        if tl["longSpanCount"] > 0:
            warnings.append(f"有 {tl['longSpanCount']} 个镜头跨度超过 8 秒（最长 {max(x['seconds'] for x in tl['longSpans'])}s）")
        if len(tl["distinctShots"]) < 2 and tl["cueCount"] > 1:
            warnings.append("镜头景别/焦点少于 2 种，画面可能过于平")

    dimensions = {
        "subtitle": round(subtitle_score, 2),
        "luma": round(luma_score, 2),
        "visual_comedy": round(pa["scores"]["visual"], 2),
        "voice_performance": round(pa["scores"]["voice"], 2),
        "rhythm_sound_cast": round(min(20.0, rhythm_score + pa["scores"]["cast"]), 2),
    }
    total = round(sum(dimensions.values()), 2)
    # rhythm_score earlier only counted reaction+sound+pacing; cast was separate. Keep rhythm_sound_cast = reaction*4+sound*4+pacing + cast(10) <= 20.
    total = round(dimensions["subtitle"] + dimensions["luma"] + dimensions["visual_comedy"] + dimensions["voice_performance"] + dimensions["rhythm_sound_cast"], 2)

    if args.stage == "final" and plan is None and args.plan is None:
        # analyze_plan already appended a blocker
        pass

    verdict = "PASS" if (not blockers and total >= args.min_score) else "NEEDS_WORK"
    top_fixes = []
    for b in blockers:
        top_fixes.append("BLOCKER: " + b)
    for w in warnings:
        top_fixes.append("WARN: " + w)

    return {
        "tool": "ai-director/director_review",
        "version": VERSION,
        "verdict": verdict,
        "stage": args.stage,
        "genre": args.genre,
        "totalScore": total,
        "minScore": args.min_score,
        "dimensions": dimensions,
        "blockers": blockers,
        "warnings": warnings,
        "topFixes": top_fixes[:8],
        "metrics": {
            "timeline": {
                "sceneCount": tl["sceneCount"],
                "cueCount": tl["cueCount"],
                "printableCues": tl["printableCues"],
                "avgSpanSeconds": tl["avgSpanSeconds"],
                "longSpanCount": tl["longSpanCount"],
                "distinctShots": tl["distinctShots"],
                "chatSeparatedGaps": tl["chatSeparatedGaps"],
            },
            "subtitle": subtitle_metrics,
            "luma": luma_metrics,
            "plan": pa["metrics"],
        },
    }


def build_parser():
    p = argparse.ArgumentParser(description="AI 导演自动审片：字幕/亮度/动作喜剧/配音/选角评分卡")
    p.add_argument("--timeline", required=True, help="时间轴 JSON（含 scenes/cues）")
    p.add_argument("--plan", help="导演计划 director-plan.json")
    p.add_argument("--signal", help="ffmpeg signalstats metadata=print 输出文件")
    p.add_argument("--subtitle-source", help="字幕组件源码，检查是否含续显实现")
    p.add_argument("--subtitle-mode", choices=["hold", "strict"], default="hold", help="hold=按续显策略审；strict=模拟每条 cue 独立显隐")
    p.add_argument("--genre", choices=["comedy", "general"], default="comedy")
    p.add_argument("--stage", choices=["draft", "final"], default="draft")
    p.add_argument("--min-score", type=float, default=80.0)
    p.add_argument("--json-out", help="把评分卡写入文件")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        result = review(args)
    except (FileNotFoundError, ValueError) as exc:
        return fail_input(str(exc))
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
