#!/usr/bin/env python3
"""viral_lab.py — 拆解记录校验、成功逻辑学习、模型组合、画题组装与题材库管理。

子命令：
  models      查看成功逻辑模型库
  model-add   新增一个模型（seed）
  validate    校验一条拆解记录
  learn       从拆解记录中学习成功逻辑（更新证据与置信度）
  combine     按平台生成模型组合单
  forge       约束 + 模型组合 → 生成画题包（brief）
  library     题材库：list / search / add / update / stats / gaps
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODELS = ROOT / "models" / "success-models.json"
DEFAULT_LIBRARY = ROOT / "library" / "topics.json"

DIMENSIONS = ("hook", "structure", "emotion", "topic", "package", "interaction", "craft")
PLATFORMS = ("bilibili", "douyin", "xiaohongshu", "weixin", "kuaishou")
MODELS_SCHEMA = "viral-models.v1"
TEARDOWN_SCHEMA = "viral-teardown.v1"
BRIEF_SCHEMA = "viral-topic-brief.v1"
TOPICS_SCHEMA = "viral-topics.v1"
TOPIC_STATUSES = ("candidate", "in-production", "published", "retired")
CONFIDENCES = ("seed", "candidate", "validated")
SIMILARITY_REJECT = 0.55
SIMILARITY_FLAG = 0.45
DIM_LABEL = {
    "hook": "钩子",
    "structure": "结构",
    "emotion": "情绪",
    "topic": "题材",
    "package": "包装",
    "interaction": "互动",
    "craft": "成片手艺",
}


def today() -> str:
    return date.today().isoformat()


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


def save_json(path, data) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- 模型库

def load_models(path) -> dict:
    doc = load_json(path)
    if doc.get("schema_version") != MODELS_SCHEMA:
        raise SystemExit(f"模型库 schema 不符：{path}")
    if not isinstance(doc.get("models"), list):
        raise SystemExit(f"模型库缺少 models 列表：{path}")
    return doc


def model_map(doc) -> dict:
    return {m["id"]: m for m in doc["models"] if isinstance(m, dict) and m.get("id")}


def resolve_model(models, dimension, spec, platform=None):
    """spec 可为完整 id、后缀或中文名。"""
    candidates = [
        m for m in models
        if m.get("dimension") == dimension and m.get("status", "active") == "active"
    ]
    scoped = [m for m in candidates if platform in m.get("platforms", [])] if platform else candidates
    matches = []
    for m in scoped:
        mid = m["id"]
        if mid == spec or mid.split(".", 1)[-1] == spec or m.get("name") == spec:
            matches.append(m)
    if not matches:
        suffix = f"（平台 {platform}）" if platform else ""
        raise SystemExit(f"找不到模型：{dimension}/{spec}{suffix}")
    if len(matches) > 1:
        names = "、".join(m["id"] for m in matches)
        raise SystemExit(f"模型指向不唯一：{dimension}/{spec} -> {names}")
    return matches[0]


def cmd_models(args):
    doc = load_models(args.models)
    models = doc["models"]
    if args.dimension:
        models = [m for m in models if m.get("dimension") == args.dimension]
    if args.confidence:
        models = [m for m in models if m.get("confidence") == args.confidence]
    if args.platform:
        models = [m for m in models if args.platform in m.get("platforms", [])]
    if args.json:
        print(json.dumps(models, ensure_ascii=False, indent=2))
        return 0
    counts = {c: sum(1 for m in models if m.get("confidence") == c) for c in CONFIDENCES}
    print(
        f"共 {len(models)} 个模型（seed {counts['seed']} / candidate {counts['candidate']} / validated {counts['validated']}）"
    )
    print("| id | 名称 | 置信度 | 证据数 | 不同创作者 |")
    print("| --- | --- | --- | --- | --- |")
    for m in models:
        print(
            f"| {m['id']} | {m.get('name', '')} | {m.get('confidence', '')} | {m.get('evidence_count', 0)} | {m.get('distinct_creators', 0)} |"
        )
    return 0


def cmd_model_add(args):
    doc = load_models(args.models)
    models = doc["models"]
    if not args.id.startswith(args.dimension + "."):
        raise SystemExit(f"模型 id 必须以 {args.dimension}. 开头：{args.id}")
    if any(m.get("id") == args.id for m in models):
        raise SystemExit(f"模型已存在：{args.id}")
    platforms = platform_list(args.platforms)
    for p in platforms:
        if p not in PLATFORMS:
            raise SystemExit(f"平台不合法：{p}")
    created = today()
    review = (date.fromisoformat(created) + timedelta(days=30)).isoformat()
    model = {
        "id": args.id,
        "dimension": args.dimension,
        "name": args.name,
        "definition": args.definition,
        "formula": args.formula,
        "fit": args.fit,
        "risk": args.risk,
        "platforms": platforms,
        "confidence": "seed",
        "status": "active",
        "evidence": [],
        "distinct_creators": 0,
        "evidence_count": 0,
        "created_at": created,
        "review_by": review,
    }
    models.append(model)
    doc["updated_at"] = created
    save_json(args.models, doc)
    print(f"ADDED {model['id']} {model['name']}（seed）")
    return 0


def platform_list(text) -> list:
    if isinstance(text, str):
        return [x.strip() for x in text.split(",") if x.strip()]
    return list(text or [])


# ---------------------------------------------------------------- 相似度 / 查重

_TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[a-z0-9]")


def bigrams(text: str) -> set:
    tokens = _TOKEN_RE.findall((text or "").lower())
    if not tokens:
        return set()
    if len(tokens) == 1:
        return {tokens[0]}
    return {tokens[i] + tokens[i + 1] for i in range(len(tokens) - 1)}


def similarity(a: str, b: str) -> float:
    ba, bb = bigrams(a), bigrams(b)
    if not ba or not bb:
        return 0.0
    return len(ba & bb) / len(ba | bb)


# ---------------------------------------------------------------- 拆解记录校验

def validate_record(record, models_by_id):
    errors = []
    if not isinstance(record, dict):
        return ["记录必须是 JSON 对象"]
    if record.get("schema_version") != TEARDOWN_SCHEMA:
        errors.append(f"schema_version 必须是 {TEARDOWN_SCHEMA}")
    for field in ("teardown_id", "platform", "title", "creator"):
        if not isinstance(record.get(field), str) or not record.get(field).strip():
            errors.append(f"缺少字段或为空：{field}")
    if record.get("platform") and record["platform"] not in PLATFORMS + ("other",):
        errors.append(f"platform 不合法：{record['platform']}")
    duration = record.get("duration_sec")
    if not isinstance(duration, (int, float)) or isinstance(duration, bool) or duration <= 0:
        errors.append("duration_sec 必须为正数")
    layers = record.get("layers")
    if not isinstance(layers, dict):
        errors.append("layers 必须是对象")
        return errors
    total = 0
    for dim, ids in layers.items():
        if dim not in DIMENSIONS:
            errors.append(f"未知维度：{dim}")
            continue
        if not isinstance(ids, list):
            errors.append(f"layers.{dim} 必须是列表")
            continue
        if len(set(ids)) != len(ids):
            errors.append(f"layers.{dim} 存在重复模型")
        for mid in ids:
            if not isinstance(mid, str) or not mid:
                errors.append(f"layers.{dim} 含非法模型 id")
                continue
            model = models_by_id.get(mid)
            if not model:
                errors.append(f"模型库中不存在：{mid}")
                continue
            if model.get("dimension") != dim:
                errors.append(f"{mid} 属于 {model.get('dimension')}，不能放进 layers.{dim}")
            total += 1
    if total == 0:
        errors.append("layers 至少命中 1 个模型")
    return errors


def cmd_validate(args):
    record = load_json(args.record)
    errors = validate_record(record, model_map(load_models(args.models)))
    if errors:
        for e in errors:
            print(f"FAIL {e}")
        return 1
    layers = record.get("layers", {})
    total = sum(len(v) for v in layers.values() if isinstance(v, list))
    print(f"OK {record.get('teardown_id', '')}（命中 {total} 个模型）")
    return 0


# ---------------------------------------------------------------- learn

def collect_record_files(paths):
    files = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files.extend(sorted(p.glob("*.json")))
        else:
            files.append(p)
    return files


def learn_from_records(records, models_doc):
    """records: 拆解记录列表；就地更新 models_doc 并返回 (changes, unknown)。"""
    evidence = {}
    for record in records:
        tid = record.get("teardown_id", "")
        creator = record.get("creator", "")
        layers = record.get("layers") or {}
        for dim in DIMENSIONS:
            for mid in layers.get(dim, []) or []:
                if not isinstance(mid, str):
                    continue
                evidence.setdefault(mid, {})[tid] = creator
    known = {m.get("id") for m in models_doc["models"]}
    unknown = sorted(mid for mid in evidence if mid not in known)
    changes = []
    for model in models_doc["models"]:
        if model.get("status") == "deprecated":
            continue
        ev = evidence.get(model["id"], {})
        items = [{"teardown_id": tid, "creator": ev[tid]} for tid in sorted(ev)]
        new_count = len(items)
        new_creators = len({x["creator"] for x in items if x.get("creator")})
        if new_creators >= 3:
            new_conf = "validated"
        elif new_count >= 1:
            new_conf = "candidate"
        else:
            new_conf = "seed"
        old_conf = model.get("confidence", "seed")
        old_count = model.get("evidence_count", 0)
        old_creators = model.get("distinct_creators", 0)
        old_total = len(model.get("evidence") or [])
        if (
            old_conf != new_conf
            or old_count != new_count
            or old_creators != new_creators
            or old_total != len(items)
        ):
            changes.append(
                {
                    "id": model["id"],
                    "name": model.get("name", ""),
                    "old": {
                        "confidence": old_conf,
                        "evidence_count": old_count,
                        "distinct_creators": old_creators,
                    },
                    "new": {
                        "confidence": new_conf,
                        "evidence_count": new_count,
                        "distinct_creators": new_creators,
                    },
                }
            )
        model["evidence"] = items
        model["evidence_count"] = new_count
        model["distinct_creators"] = new_creators
        model["confidence"] = new_conf
    return changes, unknown


def render_learn_report(changes, unknown, models_doc, file_count, record_count, skipped, write):
    models = models_doc["models"]
    conf = {c: sum(1 for m in models if m.get("confidence") == c) for c in CONFIDENCES}
    lines = []
    lines.append("# 成功逻辑学习报告")
    lines.append("")
    lines.append(f"- 日期：{today()}")
    lines.append(f"- 扫描文件：{file_count}（有效拆解：{record_count}，跳过：{len(skipped)}）")
    lines.append(f"- 模式：{'已写回模型库' if write else '预演（未写回；加 --write 才更新模型库）'}")
    lines.append("")
    lines.append(f"## 变化（{len(changes)}）")
    lines.append("")
    if changes:
        lines.append("| 模型 | 名称 | 旧置信度 | 新置信度 | 证据数 | 不同创作者 |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for c in changes:
            lines.append(
                f"| {c['id']} | {c['name']} | {c['old']['confidence']} | {c['new']['confidence']} | {c['new']['evidence_count']} | {c['new']['distinct_creators']} |"
            )
    else:
        lines.append("无变化（模型库已与拆解记录同步）。")
    lines.append("")
    lines.append("## 全库置信度分布")
    lines.append("")
    lines.append(f"- seed：{conf['seed']}")
    lines.append(f"- candidate：{conf['candidate']}")
    lines.append(f"- validated：{conf['validated']}")
    lines.append("")
    lines.append(f"## 未登记模型（{len(unknown)}）")
    lines.append("")
    if unknown:
        for mid in unknown:
            lines.append(f"- {mid}：拆解记录里出现但模型库没有；请 model-add 或检查是否拼写错误。")
    else:
        lines.append("无")
    lines.append("")
    if skipped:
        lines.append(f"## 跳过（{len(skipped)}）")
        lines.append("")
        for name, reason in skipped:
            lines.append(f"- {name}：{reason}")
        lines.append("")
    return "\n".join(lines)


def cmd_learn(args):
    models_doc = load_models(args.models)
    files = collect_record_files(args.records)
    records = []
    skipped = []
    for f in files:
        if not f.exists():
            skipped.append((str(f), "文件不存在"))
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            skipped.append((f.name, f"读取或解析失败：{exc}"))
            continue
        if not isinstance(data, dict) or data.get("schema_version") != TEARDOWN_SCHEMA:
            skipped.append((f.name, "非拆解记录"))
            continue
        if not data.get("teardown_id") or not data.get("creator") or not isinstance(data.get("layers"), dict):
            skipped.append((f.name, "缺少 teardown_id / creator / layers"))
            continue
        records.append(data)
    changes, unknown = learn_from_records(records, models_doc)
    report = render_learn_report(changes, unknown, models_doc, len(files), len(records), skipped, args.write)
    if args.write:
        models_doc["updated_at"] = today()
        save_json(args.models, models_doc)
        print(f"WROTE {args.models}")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
        print(f"REPORT {args.out}")
    print(report)
    return 0


# ---------------------------------------------------------------- 模型组合

def fixed_from_args(args) -> dict:
    return {dim: getattr(args, dim) for dim in DIMENSIONS if getattr(args, dim, "")}


def build_pools(models, platform, fixed):
    pools = {}
    for dim in DIMENSIONS:
        pool = [
            m for m in models
            if m.get("dimension") == dim
            and m.get("status", "active") == "active"
            and platform in m.get("platforms", [])
        ]
        if dim in fixed:
            pool = [resolve_model(models, dim, fixed[dim], platform)]
        if not pool:
            raise SystemExit(f"维度 {dim} 在平台 {platform} 下没有可用模型")
        pools[dim] = pool
    return pools


def combo_code(chosen) -> str:
    return "|".join(chosen[dim]["id"] for dim in DIMENSIONS)


def pick_combos(models, platform, fixed, count, rng_seed):
    rng = random.Random(rng_seed)
    pools = build_pools(models, platform, fixed)
    results = []
    seen = set()
    attempts = 0
    while len(results) < count and attempts < count * 50:
        attempts += 1
        chosen = {dim: rng.choice(pools[dim]) for dim in DIMENSIONS}
        code = combo_code(chosen)
        if code in seen:
            continue
        seen.add(code)
        results.append(chosen)
    while len(results) < count:
        results.append({dim: rng.choice(pools[dim]) for dim in DIMENSIONS})
    return results


def render_combo_sheet(platform, combos, fixed, rng_seed):
    lines = ["# 模型组合单", ""]
    lines.append(f"- 平台：{platform}")
    lines.append(f"- 随机种子：{rng_seed}")
    lines.append(f"- 生成日期：{today()}")
    if fixed:
        lines.append("- 固定维度：" + "；".join(f"{dim}={spec}" for dim, spec in fixed.items()))
    else:
        lines.append("- 固定维度：无")
    for idx, chosen in enumerate(combos, 1):
        lines.append("")
        lines.append(f"## 组合 {idx}")
        lines.append("")
        lines.append("组合码：" + combo_code(chosen))
        lines.append("")
        lines.append("| 维度 | 模型 | 公式 | 适配 | 风险 |")
        lines.append("| --- | --- | --- | --- | --- |")
        for dim in DIMENSIONS:
            m = chosen[dim]
            lines.append(
                f"| {DIM_LABEL[dim]} | {m['id']}（{m.get('name', '')}） | {m.get('formula', '')} | {m.get('fit', '')} | {m.get('risk', '')} |"
            )
    lines.append("")
    return "\n".join(lines)


def cmd_combine(args):
    models_doc = load_models(args.models)
    fixed = fixed_from_args(args)
    combos = pick_combos(models_doc["models"], args.platform, fixed, args.count, args.rng_seed)
    sheet = render_combo_sheet(args.platform, combos, fixed, args.rng_seed)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(sheet, encoding="utf-8")
        print(f"WROTE {args.out}（{len(combos)} 个组合）")
    else:
        print(sheet)
    return 0


# ---------------------------------------------------------------- forge 画题

def render_brief(record):
    lines = [f"# 画题包：{record['seed_topic']}", ""]
    lines.append("## 约束六件套")
    lines.append(f"- 平台：{record['platform']}")
    lines.append(f"- 内容支柱：{record['pillar'] or '<待填>'}")
    lines.append(f"- 目标观众：{record['audience'] or '<待填>'}")
    lines.append(f"- 痛点：{record['pain'] or '<待填>'}")
    lines.append(f"- 承诺：{record['promise'] or '<待填>'}")
    evidence = "；".join(record["evidence"]) if record["evidence"] else "<待填>"
    lines.append(f"- 证据：{evidence}")
    lines.append("")
    lines.append(f"## 候选（{len(record['candidates'])}）")
    for cand in record["candidates"]:
        lines.append("")
        lines.append(f"### 候选 {cand['index']}")
        lines.append("")
        lines.append(f"- 组合码：{cand['combo_code']}")
        lines.append(f"- 标题方向：{cand['title_direction']}")
        lines.append("")
        lines.append("| 维度 | 模型 | 公式 |")
        lines.append("| --- | --- | --- |")
        for dim in DIMENSIONS:
            lines.append(
                f"| {DIM_LABEL[dim]} | {cand['models'][dim]}（{cand['model_names'][dim]}） | {cand['formulas'][dim]} |"
            )
        lines.append("")
        lines.append("- 质检：承诺兑现了吗？证据够吗？有没有为了模板硬凑？")
    lines.append("")
    lines.append("## 查重")
    dc = record["duplicate_check"]
    if dc["closest"]:
        for item in dc["closest"]:
            mark = "[!] 相似" if item["flag"] else "[ok]"
            lines.append(f"- {mark} {item['id']}《{item['title']}》 相似度 {item['similarity']}")
        if dc["flagged"]:
            lines.append("- 结论：题材库里已有高相似选题；同一题请走 library update 或换角度，不要重复入库。")
        else:
            lines.append("- 结论：未撞车，可继续。")
    else:
        lines.append("- 题材库为空或没有可比较的标题。")
    lines.append("")
    lines.append("## 下一步")
    lines.append("1. 选一个候选，按真实素材补齐证据（录屏 / 账单 / 翻车现场）。")
    lines.append("2. 用平台 scripts/topic_score.py 打分，≥70 再开工。")
    lines.append("3. 定稿入库：viral_lab.py library add --from-brief <brief.json> --pick <n> --title 最终标题 --score <分>")
    lines.append("")
    return "\n".join(lines)


def cmd_forge(args):
    models_doc = load_models(args.models)
    models = models_doc["models"]
    fixed = fixed_from_args(args)
    combos = pick_combos(models, args.platform, fixed, args.count, args.rng_seed)
    fixed_ids = {
        dim: resolve_model(models, dim, spec, args.platform)["id"]
        for dim, spec in fixed.items()
    }
    library = load_library(args.library)
    topics = library.get("topics", [])

    closest = []
    for t in topics:
        score = similarity(args.seed_topic, t.get("title", ""))
        closest.append(
            {
                "id": t.get("id", ""),
                "title": t.get("title", ""),
                "similarity": round(score, 3),
            }
        )
    closest.sort(key=lambda x: (-x["similarity"], x["id"]))
    closest = [dict(x, flag=x["similarity"] >= SIMILARITY_FLAG) for x in closest[:3]]
    flagged = any(x["flag"] for x in closest)

    candidates = []
    for idx, chosen in enumerate(combos, 1):
        candidates.append(
            {
                "index": idx,
                "combo_code": combo_code(chosen),
                "models": {dim: chosen[dim]["id"] for dim in DIMENSIONS},
                "model_names": {dim: chosen[dim].get("name", "") for dim in DIMENSIONS},
                "formulas": {dim: chosen[dim].get("formula", "") for dim in DIMENSIONS},
                "title_direction": f"{args.seed_topic}｜{chosen['package'].get('formula', '')}",
            }
        )

    record = {
        "schema_version": BRIEF_SCHEMA,
        "generated_at": today(),
        "platform": args.platform,
        "seed_topic": args.seed_topic,
        "pillar": args.pillar,
        "audience": args.audience,
        "pain": args.pain,
        "promise": args.promise,
        "evidence": list(args.evidence or []),
        "constraints": fixed_ids,
        "count": len(candidates),
        "rng_seed": args.rng_seed,
        "duplicate_check": {
            "query": args.seed_topic,
            "threshold": SIMILARITY_FLAG,
            "flagged": flagged,
            "closest": closest,
        },
        "candidates": candidates,
    }
    brief_md = render_brief(record)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(brief_md, encoding="utf-8")
        print(f"WROTE {args.out}（{len(candidates)} 个候选；查重{'命中' if flagged else '通过'}）")
    else:
        print(brief_md)
    if args.record:
        save_json(args.record, record)
        print(f"RECORD {args.record}")
    return 0


# ---------------------------------------------------------------- 题材库

def load_library(path) -> dict:
    p = Path(path)
    if not p.exists():
        return {"schema_version": TOPICS_SCHEMA, "updated_at": today(), "topics": []}
    doc = load_json(p)
    if doc.get("schema_version") != TOPICS_SCHEMA:
        raise SystemExit(f"题材库 schema 不符：{p}")
    if not isinstance(doc.get("topics"), list):
        raise SystemExit(f"题材库缺少 topics 列表：{p}")
    return doc


def save_library(path, doc) -> None:
    doc["updated_at"] = today()
    save_json(path, doc)


def next_topic_id(topics, day: str) -> str:
    prefix = f"tp-{day.replace('-', '')}-"
    used = set()
    for t in topics:
        tid = t.get("id", "")
        if tid.startswith(prefix):
            try:
                used.add(int(tid[len(prefix):]))
            except ValueError:
                pass
    n = 1
    while n in used:
        n += 1
    return f"{prefix}{n:03d}"


def print_topic_table(topics) -> None:
    print("| id | 状态 | 分数 | 平台 | 标题 |")
    print("| --- | --- | --- | --- | --- |")
    for t in topics:
        print(
            f"| {t.get('id', '')} | {t.get('status', '')} | {t.get('score', 0)} | {','.join(t.get('platforms', []))} | {t.get('title', '')} |"
        )


def cmd_library_list(args):
    doc = load_library(args.library)
    topics = doc.get("topics", [])
    if args.status:
        topics = [t for t in topics if t.get("status") == args.status]
    if args.platform:
        topics = [t for t in topics if args.platform in t.get("platforms", [])]
    if args.archetype:
        topics = [t for t in topics if t.get("archetype") == args.archetype]
    if args.json:
        print(json.dumps(topics, ensure_ascii=False, indent=2))
        return 0
    if not topics:
        print("（没有符合条件的选题）")
        return 0
    print_topic_table(topics)
    print(f"共 {len(topics)} 条")
    return 0


def cmd_library_search(args):
    doc = load_library(args.library)
    q = args.query.strip().lower()
    hits = []
    for t in doc.get("topics", []):
        hay = " ".join(
            [
                str(t.get("id", "")),
                str(t.get("title", "")),
                str(t.get("pillar", "")),
                str(t.get("audience", "")),
                str(t.get("pain", "")),
                str(t.get("promise", "")),
                str(t.get("notes", "")),
                " ".join(t.get("lessons", []) or []),
            ]
        ).lower()
        if q and q in hay:
            hits.append(t)
    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=2))
        return 0
    if not hits:
        print(f"（没有匹配「{args.query}」的选题）")
        return 0
    print_topic_table(hits)
    print(f"共 {len(hits)} 条")
    return 0


def cmd_library_add(args):
    library = load_library(args.library)
    topics = library.setdefault("topics", [])
    index = model_map(load_models(args.models))

    brief = None
    candidate = None
    if args.from_brief:
        brief = load_json(args.from_brief)
        if brief.get("schema_version") != BRIEF_SCHEMA:
            raise SystemExit(f"brief schema 不符：{args.from_brief}")
        candidates = brief.get("candidates") or []
        if not candidates or args.pick < 1 or args.pick > len(candidates):
            raise SystemExit(f"--pick 超出范围（1..{len(candidates)}）")
        candidate = candidates[args.pick - 1]

    if not args.title or not args.title.strip():
        raise SystemExit("必须提供 --title（最终标题）")
    platforms = platform_list(args.platform or "")
    if not platforms and brief and brief.get("platform"):
        platforms = [brief["platform"]]
    for p in platforms:
        if p not in PLATFORMS:
            raise SystemExit(f"平台不合法：{p}")
    if not platforms:
        raise SystemExit("必须提供 --platform（可用逗号分隔多个）")

    archetype = args.archetype or (candidate["models"]["topic"] if candidate else "")
    if not archetype:
        raise SystemExit("必须提供 --archetype（topic.* 模型 id）")
    model = index.get(archetype)
    if not model or model.get("dimension") != "topic":
        raise SystemExit(f"archetype 必须是模型库中的 topic 模型：{archetype}")

    combo = args.combo or (candidate["combo_code"] if candidate else "")
    if combo:
        parts = [x.strip() for x in combo.split("|") if x.strip()]
        if len(parts) != len(set(parts)):
            raise SystemExit("组合里有重复模型")
        for mid in parts:
            if mid not in index:
                raise SystemExit(f"组合里有未知模型：{mid}")

    def pick(field, fallback):
        val = getattr(args, field)
        if val is not None:
            return val
        return brief.get(field, "") if brief else fallback

    pillar = pick("pillar", "")
    audience = pick("audience", "")
    pain = pick("pain", "")
    promise = pick("promise", "")
    evidence = list(args.evidence or [])
    if not evidence and brief:
        evidence = list(brief.get("evidence") or [])
    notes = args.notes or ""

    best = None
    for t in topics:
        s = similarity(args.title, t.get("title", ""))
        if best is None or s > best[1]:
            best = (t, s)
    if best and best[1] >= SIMILARITY_REJECT:
        dup_id, dup_score = best[0].get("id", ""), best[1]
        if not args.allow_duplicate:
            raise SystemExit(
                f"疑似重复：与 {dup_id} 相似度 {dup_score:.2f}（≥{SIMILARITY_REJECT}）。同一题请 update；确是新题加 --allow-duplicate 并在 --notes 说明区别。"
            )
        notes = (notes + "；" if notes else "") + f"重复放行：与 {dup_id} 相似度 {dup_score:.2f}"

    day = today()
    entry = {
        "id": next_topic_id(topics, day),
        "title": args.title.strip(),
        "status": "candidate",
        "platforms": platforms,
        "archetype": archetype,
        "pillar": pillar,
        "audience": audience,
        "pain": pain,
        "promise": promise,
        "evidence": evidence,
        "model_combo": combo,
        "source_teardowns": [],
        "score": args.score if args.score is not None else 0,
        "performance": {},
        "lessons": [],
        "notes": notes,
        "created_at": day,
        "updated_at": day,
        "published_at": "",
    }
    topics.append(entry)
    save_library(args.library, library)
    print(f"ADDED {entry['id']} {entry['title']}")
    return 0


def cmd_library_update(args):
    library = load_library(args.library)
    topics = library.get("topics", [])
    target = next((t for t in topics if t.get("id") == args.id), None)
    if not target:
        raise SystemExit(f"找不到选题：{args.id}")
    if args.title:
        target["title"] = args.title
    if args.status:
        target["status"] = args.status
    if args.score is not None:
        target["score"] = args.score
    if args.archetype:
        m = model_map(load_models(args.models)).get(args.archetype)
        if not m or m.get("dimension") != "topic":
            raise SystemExit(f"archetype 必须是 topic 模型：{args.archetype}")
        target["archetype"] = args.archetype
    perf = target.get("performance")
    if not isinstance(perf, dict):
        perf = {}
        target["performance"] = perf
    for field in ("views", "likes", "favorites", "comments"):
        val = getattr(args, field, None)
        if val is not None:
            perf[field] = val
    for lesson in args.lesson or []:
        lessons = target.setdefault("lessons", [])
        if lesson not in lessons:
            lessons.append(lesson)
    if args.note:
        old = target.get("notes", "") or ""
        if args.note not in old:
            target["notes"] = (old + "；" + args.note) if old else args.note
    for tid in args.source_teardown or []:
        st = target.setdefault("source_teardowns", [])
        if tid not in st:
            st.append(tid)
    if args.published_at:
        target["published_at"] = args.published_at
    elif target.get("status") == "published" and not target.get("published_at"):
        target["published_at"] = today()
    target["updated_at"] = today()
    save_library(args.library, library)
    print(f"UPDATED {target['id']} {target.get('title', '')}")
    return 0


def cmd_library_stats(args):
    doc = load_library(args.library)
    topics = doc.get("topics", [])
    status_counts = {s: 0 for s in TOPIC_STATUSES}
    platform_counts = {p: 0 for p in PLATFORMS}
    archetype_counts = {}
    scores = []
    for t in topics:
        st = t.get("status", "")
        if st in status_counts:
            status_counts[st] += 1
        for p in t.get("platforms", []) or []:
            if p in platform_counts:
                platform_counts[p] += 1
        arch = t.get("archetype", "") or "（未填）"
        archetype_counts[arch] = archetype_counts.get(arch, 0) + 1
        sc = t.get("score")
        if isinstance(sc, (int, float)) and sc > 0:
            scores.append(sc)
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0
    if args.json:
        print(
            json.dumps(
                {
                    "total": len(topics),
                    "avg_score": avg_score,
                    "by_status": status_counts,
                    "by_platform": platform_counts,
                    "by_archetype": archetype_counts,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print("# 题材库统计")
    print("")
    print(f"- 总数：{len(topics)}")
    print(f"- 平均分：{avg_score}")
    print("")
    print("## 按状态")
    print("| 状态 | 数量 |")
    print("| --- | --- |")
    for s in TOPIC_STATUSES:
        print(f"| {s} | {status_counts[s]} |")
    print("")
    print("## 按平台")
    print("| 平台 | 数量 |")
    print("| --- | --- |")
    for p in PLATFORMS:
        print(f"| {p} | {platform_counts[p]} |")
    print("")
    print("## 按题材模型")
    print("| 题材模型 | 数量 |")
    print("| --- | --- |")
    for arch, n in sorted(archetype_counts.items(), key=lambda x: (-x[1], x[0])):
        print(f"| {arch} | {n} |")
    return 0


def cmd_library_gaps(args):
    models_doc = load_models(args.models)
    doc = load_library(args.library)
    topics = [t for t in doc.get("topics", []) if t.get("status") != "retired"]
    if args.platform:
        topics = [t for t in topics if args.platform in t.get("platforms", [])]
    covered = {t.get("archetype") for t in topics}
    topic_models = [
        m for m in models_doc["models"]
        if m.get("dimension") == "topic" and m.get("status", "active") == "active"
    ]
    if args.platform:
        topic_models = [m for m in topic_models if args.platform in m.get("platforms", [])]
    gaps = [m for m in topic_models if m["id"] not in covered]
    scope = f"平台 {args.platform}" if args.platform else "全平台"
    print(f"# 题材缺口（{scope}）")
    print("")
    if not gaps:
        print("没有缺口：所有题材模型都有在库选题。")
        return 0
    print(f"未覆盖 {len(gaps)} 个题材模型：")
    for m in gaps:
        print(f"- {m['id']}（{m.get('name', '')}）：{m.get('definition', '')}")
        print(f"  建议：围绕公式「{m.get('formula', '')}」用 forge 生成画题候选，或 library add 手写入库。")
    return 0


# ---------------------------------------------------------------- CLI

def build_parser():
    parser = argparse.ArgumentParser(
        prog="viral_lab.py",
        description="爆款拆解 → 成功逻辑 → 模型组合 → 画题 → 题材库",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("models", help="查看模型库")
    p.add_argument("--dimension", choices=DIMENSIONS)
    p.add_argument("--confidence", choices=CONFIDENCES)
    p.add_argument("--platform", choices=PLATFORMS)
    p.add_argument("--json", action="store_true")
    p.add_argument("--models", default=str(DEFAULT_MODELS))
    p.set_defaults(func=cmd_models)

    p = sub.add_parser("model-add", help="新增 seed 模型")
    p.add_argument("--id", required=True)
    p.add_argument("--dimension", required=True, choices=DIMENSIONS)
    p.add_argument("--name", required=True)
    p.add_argument("--definition", required=True)
    p.add_argument("--formula", default="")
    p.add_argument("--fit", default="")
    p.add_argument("--risk", default="")
    p.add_argument("--platforms", default=",".join(PLATFORMS))
    p.add_argument("--models", default=str(DEFAULT_MODELS))
    p.set_defaults(func=cmd_model_add)

    p = sub.add_parser("validate", help="校验一条拆解记录")
    p.add_argument("record")
    p.add_argument("--models", default=str(DEFAULT_MODELS))
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("learn", help="从拆解记录学习成功逻辑")
    p.add_argument("--records", nargs="+", required=True)
    p.add_argument("--models", default=str(DEFAULT_MODELS))
    p.add_argument("--write", action="store_true")
    p.add_argument("--out", default="")
    p.set_defaults(func=cmd_learn)

    def add_combo_args(p):
        p.add_argument("--platform", required=True, choices=PLATFORMS)
        p.add_argument("--count", type=int, default=5)
        p.add_argument("--rng-seed", type=int, default=7)
        p.add_argument("--models", default=str(DEFAULT_MODELS))
        for dim in DIMENSIONS:
            p.add_argument(f"--{dim}", default="")

    p = sub.add_parser("combine", help="生成模型组合单")
    add_combo_args(p)
    p.add_argument("--out", default="")
    p.set_defaults(func=cmd_combine)

    p = sub.add_parser("forge", help="画题：约束 + 模型组合 → 画题包")
    add_combo_args(p)
    p.add_argument("--seed-topic", required=True)
    p.add_argument("--pillar", default="")
    p.add_argument("--audience", default="")
    p.add_argument("--pain", default="")
    p.add_argument("--promise", default="")
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--library", default=str(DEFAULT_LIBRARY))
    p.add_argument("--out", default="")
    p.add_argument("--record", default="")
    p.set_defaults(func=cmd_forge)

    lib = sub.add_parser("library", help="题材库")
    libsub = lib.add_subparsers(dest="library_command", required=True)

    p = libsub.add_parser("list", help="列出选题")
    p.add_argument("--status", choices=TOPIC_STATUSES)
    p.add_argument("--platform", choices=PLATFORMS)
    p.add_argument("--archetype")
    p.add_argument("--json", action="store_true")
    p.add_argument("--library", default=str(DEFAULT_LIBRARY))
    p.set_defaults(func=cmd_library_list)

    p = libsub.add_parser("search", help="搜索选题")
    p.add_argument("--query", required=True)
    p.add_argument("--json", action="store_true")
    p.add_argument("--library", default=str(DEFAULT_LIBRARY))
    p.set_defaults(func=cmd_library_search)

    p = libsub.add_parser("add", help="新增选题")
    p.add_argument("--from-brief", default="")
    p.add_argument("--pick", type=int, default=1)
    p.add_argument("--title", required=True)
    p.add_argument("--platform", default="")
    p.add_argument("--archetype", default="")
    p.add_argument("--pillar", default=None)
    p.add_argument("--audience", default=None)
    p.add_argument("--pain", default=None)
    p.add_argument("--promise", default=None)
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--combo", default="")
    p.add_argument("--score", type=int, default=None)
    p.add_argument("--notes", default="")
    p.add_argument("--allow-duplicate", action="store_true")
    p.add_argument("--library", default=str(DEFAULT_LIBRARY))
    p.add_argument("--models", default=str(DEFAULT_MODELS))
    p.set_defaults(func=cmd_library_add)

    p = libsub.add_parser("update", help="更新选题")
    p.add_argument("id")
    p.add_argument("--status", choices=TOPIC_STATUSES)
    p.add_argument("--title")
    p.add_argument("--score", type=int)
    p.add_argument("--archetype")
    p.add_argument("--views", type=int)
    p.add_argument("--likes", type=int)
    p.add_argument("--favorites", type=int)
    p.add_argument("--comments", type=int)
    p.add_argument("--lesson", action="append", default=[])
    p.add_argument("--note", default="")
    p.add_argument("--source-teardown", action="append", default=[])
    p.add_argument("--published-at", default="")
    p.add_argument("--library", default=str(DEFAULT_LIBRARY))
    p.add_argument("--models", default=str(DEFAULT_MODELS))
    p.set_defaults(func=cmd_library_update)

    p = libsub.add_parser("stats", help="题材库统计")
    p.add_argument("--json", action="store_true")
    p.add_argument("--library", default=str(DEFAULT_LIBRARY))
    p.set_defaults(func=cmd_library_stats)

    p = libsub.add_parser("gaps", help="题材缺口")
    p.add_argument("--platform", choices=PLATFORMS)
    p.add_argument("--library", default=str(DEFAULT_LIBRARY))
    p.add_argument("--models", default=str(DEFAULT_MODELS))
    p.set_defaults(func=cmd_library_gaps)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command in ("combine", "forge") and args.count < 1:
        parser.error("--count 必须 ≥ 1")
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
