#!/usr/bin/env python3
"""teardown.py — 视频拆解采集器：单条（B 站公开数据或本地文件）、批量、关键帧。

三种用法：
  teardown.py --bvid BVxxxxxxxxxx [--out draft.md] [--record record.json]
      只读 B 站公开接口拿元数据/标签/热评/字幕线索，生成七层拆解草稿（不下载视频）。
  teardown.py --file clip.mp4 --platform douyin [--frames-dir frames/clip]
      本地视频：ffprobe + 场景切换 + 响度 + 关键帧抽取（前 3 秒密抽 + 中段 + 切点），生成草稿。
  teardown.py --batch <视频目录> --platform douyin --out-dir out/
      批量拆一批短视频：每条视频 → 草稿 md + 记录 JSON + 关键帧目录，并写 index.md。

草稿只备好数据与素材；七层模型 layers 与 insights 留空，需人（或 Agent）看图/看字后回填。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime, date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
try:
    import viral_lab as _vlab
    DIMENSIONS = _vlab.DIMENSIONS
    PLATFORMS = _vlab.PLATFORMS
    TEARDOWN_SCHEMA = _vlab.TEARDOWN_SCHEMA
except Exception:  # pragma: no cover - 独立运行时兜底
    _vlab = None
    DIMENSIONS = ("hook", "structure", "emotion", "topic", "package", "interaction", "craft")
    PLATFORMS = ("bilibili", "douyin", "xiaohongshu", "weixin", "kuaishou")
    TEARDOWN_SCHEMA = "viral-teardown.v1"

SCHEME = "http" + "s"
API_BASE = SCHEME + "://" + "api.bilibili.com"
SITE_BASE = SCHEME + "://" + "www.bilibili.com"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
VIDEO_EXTS = (".mp4", ".mov", ".mkv", ".webm", ".m4v", ".flv", ".avi")
_BVID_RE = re.compile(r"BV[0-9A-Za-z]{10}")


def today() -> str:
    return date.today().isoformat()


def _bin(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f"本机缺少 {name}，请先安装 ffmpeg（含 ffprobe）")
    return found


def save_json(path, data) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sanitize_stem(stem: str) -> str:
    s = re.sub(r"[\W_]+", "-", (stem or "").strip().lower(), flags=re.UNICODE).strip("-")
    return s[:60] or "clip"


def make_teardown_id(ref: str, day: str | None = None) -> str:
    day = day or today()
    return f"td-{day.replace('-', '')}-{sanitize_stem(ref)}"


def extract_bvid(text: str) -> str:
    m = _BVID_RE.search(text or "")
    if not m:
        raise SystemExit(f"无法从参数里识别 BV 号：{text}")
    return m.group(0)


def pct(num, den) -> str:
    try:
        if not den:
            return "-"
        return f"{num / den * 100:.2f}%"
    except Exception:
        return "-"


def excerpt(text: str, limit: int = 1000) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit] + "……（已截断，原文共 " + str(len(text)) + " 字）"


def parse_fps(rate: str) -> float:
    if not rate or rate in ("0/0", "0"):
        return 0.0
    try:
        if "/" in rate:
            num, den = rate.split("/", 1)
            den_f = float(den)
            return float(num) / den_f if den_f else 0.0
        return float(rate)
    except (ValueError, ZeroDivisionError):
        return 0.0


# ---------------------------------------------------------------- B 站公开只读接口

def _http_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": SITE_BASE + "/"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_json(url: str):
    payload = _http_json(url)
    if payload.get("code") != 0:
        raise RuntimeError(f"接口返回 code={payload.get('code')} {payload.get('message', '')}")
    return payload.get("data")


def fetch_raw_json(url: str):
    return _http_json(url)


def base_meta(platform: str, ref: str) -> dict:
    return {
        "platform": platform,
        "ref": ref,
        "teardown_id": make_teardown_id(ref),
        "title": "",
        "creator": "",
        "published_at": "",
        "duration_sec": 0,
        "stats": {"view": 0, "like": 0, "coin": 0, "favorite": 0, "reply": 0, "danmaku": 0},
        "tags": [],
        "replies": [],
        "subtitle_excerpt": "",
        "local": None,
        "frames": [],
        "transcript_excerpt": "",
    }


def bilibili_meta(bvid: str, teardown_id: str | None = None) -> dict:
    view = fetch_json(f"{API_BASE}/x/web-interface/view?bvid={bvid}")
    if not isinstance(view, dict):
        raise RuntimeError("view 接口返回为空")
    aid = view.get("aid")
    cid = view.get("cid")
    meta = base_meta("bilibili", bvid)
    meta["teardown_id"] = teardown_id or make_teardown_id(bvid)
    meta["title"] = view.get("title") or ""
    meta["creator"] = (view.get("owner") or {}).get("name") or ""
    pubdate = view.get("pubdate")
    if pubdate:
        meta["published_at"] = datetime.fromtimestamp(pubdate).strftime("%Y-%m-%d")
    meta["duration_sec"] = view.get("duration") or 0
    stat = view.get("stat") or {}
    meta["stats"] = {
        "view": stat.get("view", 0),
        "like": stat.get("like", 0),
        "coin": stat.get("coin", 0),
        "favorite": stat.get("favorite", 0),
        "reply": stat.get("reply", 0),
        "danmaku": stat.get("danmaku", 0),
    }
    try:
        tags = fetch_json(f"{API_BASE}/x/tag/archive/tags?bvid={bvid}")
        if isinstance(tags, list):
            meta["tags"] = [t.get("tag_name") for t in tags if isinstance(t, dict) and t.get("tag_name")]
    except Exception:
        meta["tags"] = []
    if aid is not None:
        try:
            rep = fetch_json(f"{API_BASE}/x/v2/reply?type=1&oid={aid}&sort=2&ps=10&pn=1")
            raw = (rep.get("replies") or []) if isinstance(rep, dict) else []
            meta["replies"] = [
                {
                    "author": (r.get("member") or {}).get("uname", ""),
                    "like": r.get("like", 0),
                    "message": (r.get("content") or {}).get("message", ""),
                }
                for r in raw
                if isinstance(r, dict)
            ]
        except Exception:
            meta["replies"] = []
    if aid is not None and cid is not None:
        try:
            player = fetch_json(f"{API_BASE}/x/player/v2?bvid={bvid}&cid={cid}")
            subs = ((player.get("subtitle") or {}).get("subtitles") or []) if isinstance(player, dict) else []
            tracks = [s.get("lan_doc") or s.get("lan") or "" for s in subs if isinstance(s, dict)]
            meta["subtitle_tracks"] = [t for t in tracks if t]
            if subs and isinstance(subs[0], dict):
                url = subs[0].get("subtitle_url") or ""
                if url.startswith("//"):
                    url = SCHEME + ":" + url
                if url:
                    body = fetch_raw_json(url)
                    rows = body.get("body") if isinstance(body, dict) else None
                    if isinstance(rows, list):
                        text = " ".join((r.get("content") or "").strip() for r in rows if isinstance(r, dict))
                        meta["subtitle_excerpt"] = excerpt(re.sub(r"\s+", " ", text), 1200)
        except Exception:
            pass
    return meta


def apply_overrides(meta: dict, args) -> None:
    if getattr(args, "title", ""):
        meta["title"] = args.title
    if getattr(args, "creator", ""):
        meta["creator"] = args.creator
    if getattr(args, "published_at", ""):
        meta["published_at"] = args.published_at
    if getattr(args, "duration_sec", None):
        meta["duration_sec"] = args.duration_sec
    if getattr(args, "tags", ""):
        meta["tags"] = [x.strip() for x in args.tags.split(",") if x.strip()]
    mapping = {
        "views": "view",
        "likes": "like",
        "coins": "coin",
        "favorites": "favorite",
        "comments": "reply",
        "danmaku": "danmaku",
    }
    stats = meta.setdefault("stats", {})
    for attr, key in mapping.items():
        val = getattr(args, attr, None)
        if val is not None:
            stats[key] = val


# ---------------------------------------------------------------- 本地视频分析

def ffprobe_info(path) -> dict:
    cmd = [
        _bin("ffprobe"),
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe 失败：{(proc.stderr or '').strip()[:200]}")
    data = json.loads(proc.stdout or "{}")
    fmt = data.get("format") or {}
    streams = data.get("streams") or []
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = any(s.get("codec_type") == "audio" for s in streams)
    duration = float(fmt.get("duration") or (video or {}).get("duration") or 0)
    width = int((video or {}).get("width") or 0)
    height = int((video or {}).get("height") or 0)
    fps = parse_fps((video or {}).get("avg_frame_rate") or (video or {}).get("r_frame_rate") or "0/0")
    return {
        "width": width,
        "height": height,
        "fps": round(fps, 2),
        "duration": duration,
        "has_audio": audio,
    }


def detect_scenes(path, threshold: float = 0.30, cap: int = 20) -> list:
    cmd = [
        _bin("ffmpeg"),
        "-hide_banner",
        "-i", str(path),
        "-an",
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-f", "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    times = []
    for m in re.finditer(r"pts_time:([0-9]+(?:\.[0-9]+)?)", proc.stderr or ""):
        t = round(float(m.group(1)), 2)
        if t > 0 and t not in times:
            times.append(t)
    return times[:cap]


def detect_loudness(path) -> dict:
    cmd = [
        _bin("ffmpeg"),
        "-hide_banner",
        "-i", str(path),
        "-vn",
        "-af", "volumedetect",
        "-f", "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    text = proc.stderr or ""
    mean = re.search(r"mean_volume:\s*(-?[0-9.]+)\s*dB", text)
    peak = re.search(r"max_volume:\s*(-?[0-9.]+)\s*dB", text)
    return {
        "mean_db": float(mean.group(1)) if mean else None,
        "max_db": float(peak.group(1)) if peak else None,
    }


def plan_frame_times(duration: float, scene_times=None, max_frames: int = 12) -> list:
    """前 3 秒密抽（0/0.5/1/2/3）+ 中段 25/50/75% + 场景切换点，去重后不超过 max_frames。"""
    times = []
    for t in (0.0, 0.5, 1.0, 2.0, 3.0):
        if t < duration:
            times.append(round(t, 2))
    for frac in (0.25, 0.5, 0.75):
        t = round(duration * frac, 2)
        if 0 < t < duration:
            times.append(t)
    for t in (scene_times or [])[:6]:
        if 0 < t < duration:
            times.append(round(float(t), 2))
    uniq = []
    for t in sorted(times):
        if not uniq or t - uniq[-1] >= 0.3:
            uniq.append(t)
    if len(uniq) > max_frames:
        head = uniq[:5]
        rest = uniq[5:]
        slots = max(1, max_frames - len(head))
        picked = []
        for i in range(slots):
            idx = int(i * len(rest) / slots)
            if idx < len(rest):
                picked.append(rest[idx])
        merged = []
        for t in head + picked:
            if t not in merged:
                merged.append(t)
        uniq = merged[:max_frames]
    return uniq


def extract_frames(video_path, times, frames_dir, prefix: str) -> list:
    ffmpeg = _bin("ffmpeg")
    out_dir = Path(frames_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for i, t in enumerate(times, 1):
        target = out_dir / f"{prefix}-{i:02d}-{t:05.2f}s.jpg"
        cmd = [
            ffmpeg,
            "-hide_banner",
            "-loglevel", "error",
            "-y",
            "-ss", f"{t}",
            "-i", str(video_path),
            "-frames:v", "1",
            "-q:v", "3",
            str(target),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0 and target.exists():
            files.append({"index": i, "time_sec": round(t, 2), "file": str(target)})
    return files


def read_transcript(path: str) -> str:
    p = Path(path)
    if not p.exists():
        return ""
    text = p.read_text(encoding="utf-8", errors="ignore")
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.isdigit():
            continue
        if "-->" in line:
            continue
        if line.upper().startswith(("WEBVTT", "NOTE")):
            continue
        if re.fullmatch(r"\[?[0-9:.]+\]?", line):
            continue
        lines.append(line)
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def local_meta(file_path, platform: str = "other", args=None, frames_dir: str = "", prefix: str = "", transcript_path: str = "") -> dict:
    p = Path(file_path)
    if not p.exists():
        raise RuntimeError(f"文件不存在：{p}")
    meta = base_meta(platform, p.name)
    meta["teardown_id"] = getattr(args, "teardown_id", None) or make_teardown_id(p.stem)
    meta["title"] = p.stem
    info = ffprobe_info(p)
    meta["duration_sec"] = round(info["duration"], 2)
    meta["local"] = dict(info)
    meta["local"]["scene_cuts"] = []
    meta["local"]["loudness"] = {}
    if info["duration"] > 0:
        try:
            meta["local"]["scene_cuts"] = detect_scenes(p)
        except Exception:
            meta["local"]["scene_cuts"] = []
        try:
            meta["local"]["loudness"] = detect_loudness(p)
        except Exception:
            meta["local"]["loudness"] = {}
    if transcript_path:
        meta["transcript_excerpt"] = excerpt(read_transcript(transcript_path))
    if frames_dir and not getattr(args, "no_frames", False) and info["duration"] > 0:
        times = plan_frame_times(meta["duration_sec"], meta["local"].get("scene_cuts"), getattr(args, "max_frames", 12) or 12)
        meta["frames"] = extract_frames(p, times, frames_dir, prefix or sanitize_stem(p.stem))
    return meta


# ---------------------------------------------------------------- 渲染

def model_hints() -> dict:
    try:
        doc = _vlab.load_models(_vlab.DEFAULT_MODELS)
    except Exception:
        return {}
    out = {}
    for dim in DIMENSIONS:
        out[dim] = " / ".join(
            m["id"] for m in doc["models"]
            if m.get("dimension") == dim and m.get("status", "active") == "active"
        )
    return out


def build_record(meta: dict) -> dict:
    return {
        "schema_version": TEARDOWN_SCHEMA,
        "teardown_id": meta.get("teardown_id", ""),
        "platform": meta.get("platform", "other"),
        "ref": meta.get("ref", ""),
        "title": meta.get("title", "") or "<待填>",
        "creator": meta.get("creator", "") or "待人工核对",
        "published_at": meta.get("published_at", "") or "",
        "duration_sec": meta.get("duration_sec", 0) or 0,
        "stats": meta.get("stats", {}),
        "layers": {dim: [] for dim in DIMENSIONS},
        "insights": {
            "first_3s": "",
            "first_30s": "",
            "timeline": [],
            "peak_points": [],
            "reusable": [],
            "not_reusable": [],
            "evidence_note": "",
        },
    }


def render_draft(meta: dict) -> str:
    stats = meta.get("stats") or {}
    view = stats.get("view", 0) or 0
    lines = []
    lines.append(f"# 拆解草稿：{meta.get('title') or '<待填>'}")
    lines.append("")
    lines.append("> teardown.py 已备好数据与关键帧；七层模型与洞察需要人（或 Agent 看图/看字）判断后回填，再用 validate + learn 入库。")
    lines.append("")
    lines.append("## 数据卡")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("| --- | --- |")
    lines.append(f"| 平台 | {meta.get('platform', '')} |")
    lines.append(f"| 引用 | {meta.get('ref', '')} |")
    lines.append(f"| 创作者 | {meta.get('creator', '') or '待人工核对'} |")
    lines.append(f"| 发布日期 | {meta.get('published_at', '') or '<待填>'} |")
    lines.append(f"| 时长（秒） | {meta.get('duration_sec', 0)} |")
    lines.append(f"| 播放/观看 | {view} |")
    lines.append(f"| 点赞 | {stats.get('like', 0)}（{pct(stats.get('like', 0), view)}） |")
    lines.append(f"| 投币 | {stats.get('coin', 0)}（{pct(stats.get('coin', 0), view)}） |")
    lines.append(f"| 收藏 | {stats.get('favorite', 0)}（{pct(stats.get('favorite', 0), view)}） |")
    lines.append(f"| 评论 | {stats.get('reply', 0)}（{pct(stats.get('reply', 0), view)}） |")
    lines.append(f"| 弹幕 | {stats.get('danmaku', 0)}（{pct(stats.get('danmaku', 0), view)}） |")
    lines.append("")
    tags = meta.get("tags") or []
    if tags:
        lines.append("## 标签 / 话题")
        lines.append("")
        lines.append("- " + " · ".join(tags))
        lines.append("")
    tracks = meta.get("subtitle_tracks") or []
    if tracks:
        lines.append("字幕轨：" + " / ".join(tracks))
        lines.append("")
    replies = meta.get("replies") or []
    if replies:
        lines.append(f"## 高赞评论（前 {len(replies)}）")
        lines.append("")
        for i, r in enumerate(replies, 1):
            msg = (r.get("message") or "").replace("\n", " ")
            lines.append(f"{i}. [{r.get('like', 0)} 赞] {r.get('author', '')}：{msg}")
        lines.append("")
    sub = meta.get("subtitle_excerpt") or ""
    if sub:
        lines.append("## 字幕摘录")
        lines.append("")
        lines.append(sub)
        lines.append("")
    tr = meta.get("transcript_excerpt") or ""
    if tr:
        lines.append("## 口播 / 字幕文件摘录")
        lines.append("")
        lines.append(tr)
        lines.append("")
    local = meta.get("local")
    if local:
        lines.append("## 本地视频分析")
        lines.append("")
        audio = "有" if local.get("has_audio") else "无"
        lines.append(f"- 分辨率：{local.get('width', 0)}×{local.get('height', 0)}；帧率：{local.get('fps', 0)} fps；音轨：{audio}")
        cuts = local.get("scene_cuts") or []
        lines.append("- 场景切换点（秒）：" + ("、".join(str(x) for x in cuts) if cuts else "未检出"))
        loud = local.get("loudness") or {}
        if loud.get("mean_db") is not None or loud.get("max_db") is not None:
            lines.append(f"- 响度：平均 {loud.get('mean_db', '-')} dB，峰值 {loud.get('max_db', '-')} dB")
        lines.append("")
    frames = meta.get("frames") or []
    if frames:
        lines.append(f"## 关键帧（{len(frames)} 张，先看图再回填）")
        lines.append("")
        for fr in frames:
            lines.append(f"- 第 {fr['index']:02d} 张 @ {fr['time_sec']:.2f}s：{fr['file']}")
        lines.append("")
    else:
        lines.append("## 关键帧")
        lines.append("")
        lines.append("- 本次未抽帧。本地视频加 --frames-dir <目录>（或批量模式默认抽）即可得到前 3 秒密抽 + 中段 + 场景切换点的图片序列。")
        lines.append("")
    lines.append("## 七层模型回填")
    lines.append("")
    lines.append("| 维度 | 命中的模型 id | 判断依据（写人话 + 时间点/证据） |")
    lines.append("| --- | --- | --- |")
    for dim in DIMENSIONS:
        lines.append(f"| {dim} |  |  |")
    lines.append("")
    hints = model_hints()
    if hints:
        lines.append("模型库可选 id（供对照，可多选，可不选）：")
        lines.append("")
        for dim in DIMENSIONS:
            lines.append(f"- {dim}：{hints.get(dim, '')}")
        lines.append("")
    lines.append("## 洞察回填")
    lines.append("")
    lines.append("- first_3s：前 3 秒的画面 + 第一句话做了什么")
    lines.append("- first_30s：前 30 秒给了什么承诺 / 钩子")
    lines.append("- timeline：按段落列时间线（时间点 + 功能）")
    lines.append("- peak_points：至少 3 个峰值点（情绪 / 信息 / 转折）")
    lines.append("- reusable：可迁移的成功逻辑（对应上面模型 id）")
    lines.append("- not_reusable：不可复制的部分（人设 / 资源 / 时机）")
    lines.append("- evidence_note：数据与素材来源说明")
    lines.append("")
    lines.append("## 下一步")
    lines.append("")
    lines.append("1. 看完关键帧与文本，把上表与洞察填进草稿，另存为记录 JSON（参考 templates/teardown-record.json）。")
    lines.append("2. python3 viral_lab.py validate <记录.json>")
    lines.append("3. python3 viral_lab.py learn --records <记录目录> --write")
    lines.append("")
    return "\n".join(lines)


def write_or_print(meta: dict, out_md: str, out_record: str) -> None:
    draft = render_draft(meta)
    if out_md:
        p = Path(out_md)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(draft, encoding="utf-8")
        print(f"WROTE {out_md}")
    else:
        print(draft)
    if out_record:
        save_json(out_record, build_record(meta))
        print(f"RECORD {out_record}")


# ---------------------------------------------------------------- 命令

def cmd_bilibili(args) -> int:
    bvid = extract_bvid(args.bvid)
    try:
        meta = bilibili_meta(bvid, args.teardown_id)
    except Exception as exc:
        raise SystemExit(f"拉取 B 站数据失败：{exc}（可改用 --file 本地视频，或稍后重试）")
    apply_overrides(meta, args)
    if args.transcript:
        meta["transcript_excerpt"] = excerpt(read_transcript(args.transcript))
    write_or_print(meta, args.out, args.record)
    return 0


def cmd_file(args) -> int:
    if not Path(args.file).exists():
        raise SystemExit(f"文件不存在：{args.file}")
    try:
        meta = local_meta(
            args.file,
            args.platform or "other",
            args,
            frames_dir=args.frames_dir,
            prefix=sanitize_stem(Path(args.file).stem),
            transcript_path=args.transcript,
        )
    except RuntimeError as exc:
        raise SystemExit(str(exc))
    apply_overrides(meta, args)
    write_or_print(meta, args.out, args.record)
    return 0


def cmd_batch(args) -> int:
    src = Path(args.batch)
    if not src.is_dir():
        raise SystemExit(f"批量目录不存在：{src}")
    files = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS)
    if not files:
        raise SystemExit(f"目录里没有视频文件（支持 {' '.join(VIDEO_EXTS)}）：{src}")
    platform = args.platform or "other"
    out_dir = Path(args.out_dir)
    records_dir = Path(args.records_dir) if args.records_dir else out_dir / "records"
    frames_root = None if args.no_frames else (Path(args.frames_dir) if args.frames_dir else out_dir / "frames")
    out_dir.mkdir(parents=True, exist_ok=True)
    records_dir.mkdir(parents=True, exist_ok=True)
    ok = 0
    failed = []
    index_lines = [
        "# 批量拆解索引",
        "",
        f"- 来源目录：{src}",
        f"- 平台：{platform}",
        f"- 生成日期：{today()}",
        f"- 视频数：{len(files)}",
        "",
        "| 视频 | 时长（秒） | 草稿 | 记录 | 关键帧 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for f in files:
        stem = sanitize_stem(f.stem)
        tid = f"td-{today().replace('-', '')}-{stem}"
        transcript = ""
        for ext in (".srt", ".vtt", ".txt"):
            cand = f.with_suffix(ext)
            if cand.exists():
                transcript = str(cand)
                break
        sub_args = argparse.Namespace(
            teardown_id=tid,
            title="",
            creator="",
            published_at="",
            duration_sec=None,
            views=None,
            likes=None,
            coins=None,
            favorites=None,
            comments=None,
            danmaku=None,
            tags="",
            max_frames=args.max_frames,
            no_frames=args.no_frames,
        )
        try:
            fdir = str(frames_root / stem) if frames_root else ""
            meta = local_meta(
                f,
                platform,
                sub_args,
                frames_dir=fdir,
                prefix=stem,
                transcript_path=transcript,
            )
            apply_overrides(meta, sub_args)
            md_path = out_dir / f"{stem}.md"
            rec_path = records_dir / f"{stem}.json"
            md_path.write_text(render_draft(meta), encoding="utf-8")
            save_json(rec_path, build_record(meta))
            index_lines.append(
                f"| {f.name} | {meta.get('duration_sec', 0)} | {md_path.name} | {rec_path.name} | {len(meta.get('frames', []))} |"
            )
            print(f"OK {f.name} -> {md_path}")
            ok += 1
        except Exception as exc:  # noqa: BLE001
            failed.append((f.name, str(exc)))
            print(f"FAIL {f.name}: {exc}")
    index_lines.append("")
    index_lines.append(f"成功 {ok} / 失败 {len(failed)}")
    if failed:
        index_lines.append("")
        index_lines.append("## 失败")
        for name, err in failed:
            index_lines.append(f"- {name}：{err}")
    index_path = out_dir / "index.md"
    index_path.write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    print(f"BATCH ok={ok} failed={len(failed)} index={index_path}")
    return 0 if not failed else 1


def add_common_args(p):
    p.add_argument("--teardown-id", default="")
    p.add_argument("--title", default="")
    p.add_argument("--creator", default="")
    p.add_argument("--published-at", default="")
    p.add_argument("--duration-sec", type=float)
    p.add_argument("--views", type=int)
    p.add_argument("--likes", type=int)
    p.add_argument("--coins", type=int)
    p.add_argument("--favorites", type=int)
    p.add_argument("--comments", type=int)
    p.add_argument("--danmaku", type=int)
    p.add_argument("--tags", default="")
    p.add_argument("--transcript", default="")
    p.add_argument("--out", default="")
    p.add_argument("--record", default="")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="teardown.py",
        description="视频拆解采集器：B 站公开数据 / 本地视频 / 批量短视频 + 关键帧",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--bvid", help="B 站 BV 号（或包含 BV 号的分享文本/链接），只读公开接口")
    group.add_argument("--file", help="本地视频文件（mp4/mov/mkv/webm…），抽帧 + 分析")
    group.add_argument("--batch", help="本地视频目录，批量拆解")
    parser.add_argument("--platform", choices=list(PLATFORMS) + ["other"], default="other")
    parser.add_argument("--frames-dir", default="")
    parser.add_argument("--max-frames", type=int, default=12)
    parser.add_argument("--no-frames", action="store_true")
    parser.add_argument("--out-dir", default="")
    parser.add_argument("--records-dir", default="")
    add_common_args(parser)
    parser.set_defaults(func=None)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.bvid:
        return cmd_bilibili(args)
    if args.file:
        return cmd_file(args)
    if args.batch:
        if not args.out_dir:
            parser.error("--batch 需要 --out-dir <输出目录>")
        return cmd_batch(args)
    parser.error("需要 --bvid、--file 或 --batch 之一")
    return 2


if __name__ == "__main__":
    sys.exit(main())
