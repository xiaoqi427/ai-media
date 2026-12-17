#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 6 大主题生成结构化 AI 提示词。只输出文本，不联网。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TOOLS = ["文心一言", "DeepSeek", "可灵", "即创", "即梦", "剪映", "Midjourney"]
PLATFORMS = {"video": "视频号短视频", "article": "公众号图文", "both": "视频号 + 公众号"}

SUBTYPES = {
    "positioning": ["general"],
    "title": ["general"],
    "copy": ["commerce", "humor", "interactive", "story", "practical", "commentary"],
    "script": ["literary", "shotlist", "fission"],
    "material": ["cover", "illustration", "3d", "gif", "firstlast", "album", "talkinghead"],
    "operations": ["goal", "kpi", "review", "keyword"],
    "case": ["analysis"],
}

DEFAULT_SUBTYPE = {
    "positioning": "general",
    "title": "general",
    "copy": "commerce",
    "script": "literary",
    "material": "cover",
    "operations": "goal",
    "case": "analysis",
}

TOOL_NOTES = {
    "文心一言": "用中文口语化表达；平台规则不是它的强项，合规结论需人工核对。",
    "DeepSeek": "用表格和分点输出；要求它标注假设，避免顺着 brief 编理由。",
    "可灵": "镜头描述要具体：主体、动作、镜头、光线、时长；一次只生成 3–5 秒。",
    "即创": "适合电商/口播/裂变；数字人必须确认肖像与声音授权。",
    "即梦": "中文提示词友好；文字容易乱码，封面字后期加。",
    "剪映": "输出剪辑步骤、字幕规则、导出参数；不代替人工改错字。",
    "Midjourney": "用英文提示词；中文概念先翻译；文字后期加。",
}

COMMON_RULES = """硬约束：
1. 不编造个人经历、案例、收入、粉丝、阅读、成交、专家或机构背书。
2. 不使用绝对化用语：最、第一、唯一、100%、永久、根治、稳赚、零风险、国家级、顶级。
3. 不侵权：不复制他人脚本、封面、图片、音乐、字体；不使用未授权人脸/声音。
4. AI 生成的画面、配音、数字人、文案，发布时按微信要求声明。
5. 没有依据的地方写“待确认”，不要用看似合理的数字填空。
6. 输出后列出你使用的假设，以及需要我补充的证据。"""


def header(args, task):
    count = args.count if args.count is not None else default_count(args.theme)
    return f"""你是微信视频号/公众号的资深运营顾问，现在使用【{args.tool}】完成一项内容生产任务。

【平台】{PLATFORMS[args.platform]}
【主题】{args.theme} / {args.subtype}
【真实 brief】
{args.brief.strip()}

【目标受众】{args.audience}
【目标】{args.goal}
【语气】{args.tone}
【数量】{count}

【本次任务】
{task}

【工具提示】
{TOOL_NOTES[args.tool]}

{COMMON_RULES}
"""


def default_count(theme):
    return {"title": 20, "copy": 3, "script": 3, "material": 3, "operations": 1, "case": 1, "positioning": 3}[theme]


def positioning_prompt(args):
    return header(args, """请完成账号定位，不要先写标题或脚本。
1. 先列出 10 个我必须回答、但可能没想清楚的问题，按行业、用户、内容、产品、人设分组。
2. 基于 brief 给出 3 个候选定位。每个写：一句话定位、目标用户、核心问题、我的证据、内容支柱、变现路径、最大风险。
3. 按需求、竞争、证据、变现、可持续各 1–5 分打分，并说明扣分原因。
4. 给出 7 天验证计划：每天发什么、看什么数据、第 7 天怎么判断继续/收窄/放弃。
5. 明确写出“不做什么”。
输出：Markdown 表格 + 结论。""")


def title_prompt(args):
    return header(args, """请先提炼 5 个卖点，每个卖点标注“正文需要什么证据”。
然后写标题，按以下 5 类均匀分配：
- 对比式：同样 X，为什么 A 比 B……
- 数字式：数字 + 对象 + 结果/代价
- 热词式：热词 + 具体场景 + 我的判断
- 疑问式：为什么/如何/到底 + 具体问题
- 对话式：有人说/有人问 + 我的回应

每个标题标注：类型、承诺点、所需证据、适用平台、合规风险。
最后选 3 个推荐标题，说明推荐理由。
不要标题党、不要绝对化、不要虚构数据。""")


def copy_prompt(args):
    tasks = {
        "commerce": """写 3 版 60 秒短视频带货口播。
结构：场景钩子 → 问题 → 产品怎么解决 → 证据 → 权益/报价 → 动作。
每版标注：适用人群、不适用人群、需要展示的证据、广告标注位置。
不要编造销量、评价、专家背书；不承诺零风险。""",
        "humor": """先给 5 个 15 秒段子方向，我选一个后你再写完整版。
结构：共鸣场景 → 正常反应 → 升级 → 反转。
不拿疾病、灾难、弱势群体、地域、性别、职业群体开玩笑；不影射真实个人/公司。""",
        "interactive": """写 3 版互动文案，目的是让用户评论/投票/分享经验。
结构：一个具体问题 → 两个选项 → 我的选择 → 邀请用户说自己的。
不诱导转发抽奖、不写“不转不是中国人”。""",
        "story": """写 3 版故事型文案。
结构：人物 → 困境 → 选择 → 结果 → 回扣观点。
故事必须真实，或明确标注“虚构示例”；不把别人的故事说成自己的。
细节要具体：时间、地点、动作、一句对话。""",
        "practical": """写 3 版实用干货文案。
结构：痛点 → 结论前置 → 3–5 步 → 证据/示例 → 常见错误 → 清单。
一步只做一件事；能给模板就给模板；不写“万能方法”“一招搞定”。""",
        "commentary": """写 3 版影视解说文案。
结构：钩子（冲突/悬念）→ 背景 → 关键情节 → 转折 → 主题/观点 → 互动。
不搬运原片长片段；不歪曲原作；标题不剧透式骗点击。""",
    }
    return header(args, tasks[args.subtype] + "\n每版标注：需要我补的真实证据、可能踩的合规点。")


def script_prompt(args):
    tasks = {
        "literary": """写 3 版 60 秒文学脚本。
每版结构：0–3 秒钩子（3 个备选）→ 问题/代价 → 方法/故事 → 证据/反转 → CTA。
每句不超过 25 字，适合口播；标注画面提示与字幕。
不要设计无法拍摄的镜头；没有证据的地方写“待补”。""",
        "shotlist": """把 brief 中的脚本转成分镜头脚本。
字段：镜号、时间、景别、画面、运镜、台词/旁白、字幕、音效/BGM、素材来源。
每个镜头 2–5 秒；区分实拍、录屏、AI 空镜、图片；需要补拍的镜头单独列出。
总时长控制在 60 秒内。""",
        "fission": """把 brief 中的核心脚本裂变成 3 版。
固定：核心观点、证据、CTA。
变化：钩子、受众、场景、叙事顺序。
每版必须重写结尾，不能同一句话换皮。
输出：3 版对照表 + 每版适用人群 + 每版风险。""",
    }
    return header(args, tasks[args.subtype] + "\n最后用 8 条脚本门自检：一个主题、3 秒钩子、可拍、口语、字幕、证据、CTA、AI 声明。")


def material_prompt(args):
    tasks = {
        "cover": """写 5 个封面方案。
每个方案：主视觉、人物/产品位置、背景、光线、色调、3–6 个大字、比例（9:16/3:4/6:7）、负面词。
要求：手机尺寸能看清；关键信息避开平台 UI；中文大字后期加，不让 AI 直接生成。
不要伪造真实截图/证书/数据。""",
        "illustration": """写 3 个插图方案，用于解释一个概念。
每个方案：要解释什么、主体、场景、构图、风格、比例、负面词。
风格统一；不生成真实截图/聊天记录/数据图表；中文标签后期加。""",
        "3d": """写 3 个 3D 平面图方案，用于流程/结构/对比。
提示词包含：isometric、clean background、soft light、consistent palette、no text。
说明后期要加的中文标签；不伪装成真实产品照片。""",
        "gif": """写一个 3–5 秒电商网页动图方案。
包含：录屏/剪辑步骤、循环首尾、尺寸/帧率、文件大小、需要展示的页面/按钮/权益。
不伪造后台数据、订单、聊天记录。""",
        "firstlast": """写一个“首尾帧”逆生长镜头方案。
包含：首帧、尾帧、主体位置、镜头运动、光线、时长、提示词、失败重试方案。
一次 3–5 秒；不用于伪造真实事件/新闻现场。""",
        "album": """写一个“剪同款”动态相册方案。
包含：照片顺序（起点→变化→结果）、模板选择、文字、音乐、时长、转场、导出规格。
不盗用他人模板中的肖像/商标/作品。""",
        "talkinghead": """写一个“剪口播”方案。
包含：录前准备、3–5 分钟原始口播、停顿/口误剪辑、自动字幕改错、每 5–8 秒画面变化、B-roll、导出参数。
数字人必须声明 AI，并确认肖像/声音授权。""",
    }
    return header(args, tasks[args.subtype] + "\n最后列出：版权/肖像/商标风险、AI 声明位置、需要人工补拍的部分。")


def operations_prompt(args):
    tasks = {
        "goal": """把 brief 里的模糊目标改成可执行目标。
要求：30 天只设一个主目标；写清起点、终点、时间、衡量口径、责任人；拆成内容/发布/互动/转化四层。
不要用“提升影响力”“打造 IP”这种无法衡量的词。""",
        "kpi": """为 brief 里的账号设计 KPI 树。
分曝光、内容、社交、增长、转化五层；每层 1–2 个指标，写清口径与数据来源。
区分领先指标与滞后指标；不要编造行业均值。""",
        "review": """根据 brief 中的数据做复盘。
要求：区分事实与推测；找 3 个最可能影响数据的变量；每个变量给一个下轮可验证实验；明确“下周只改一个变量”。
没有数据就说“无法判断”，不要编造行业均值。""",
        "keyword": """做关键词研究。
输出：核心词 1 个、长尾词 3–5 个、问题词 5 个、品牌词；每个词标注来源、是否验证、用在哪（标题/口播/字幕/描述/合集）。
不要堆砌无关热词；不伪造搜索量。""",
    }
    return header(args, tasks[args.subtype] + "\n最后给一个“下周怎么验证”的动作。")


def case_prompt(args):
    return header(args, """按以下 8 问拆解案例：
1. 起点/资源/约束是什么？
2. 解决了什么具体问题？
3. 定位/人设是什么？
4. 选题和标题为什么有效？
5. 文案/脚本结构是什么？
6. 素材/制作有什么可复用？
7. 运营动作是什么？
8. 结果是什么，口径是什么，能否验证？
把“事实”和“推测”分开；没有来源写“未获取”；不把案例说成自己的。
最后给 1–3 条可迁移规律和 1 条不能照搬的部分。""")


BUILDERS = {
    "positioning": positioning_prompt,
    "title": title_prompt,
    "copy": copy_prompt,
    "script": script_prompt,
    "material": material_prompt,
    "operations": operations_prompt,
    "case": case_prompt,
}

CHECKLIST = [
    "事实有来源，假设有标注",
    "没有编造数据/案例/经历",
    "没有绝对化/虚假承诺",
    "没有侵权/肖像/商标风险",
    "格式符合平台规格",
    "AI 声明已准备",
]


def main():
    parser = argparse.ArgumentParser(description="生成微信视频号/公众号 AI 内容提示词（不联网）")
    parser.add_argument("theme", choices=list(BUILDERS), help="主题")
    parser.add_argument("--brief", required=True, help="真实 brief：受众、问题、证据、约束")
    parser.add_argument("--tool", default="DeepSeek", choices=TOOLS, help="目标 AI 工具")
    parser.add_argument("--platform", default="both", choices=list(PLATFORMS), help="发布平台")
    parser.add_argument("--subtype", default="", help="子类型，见各主题说明")
    parser.add_argument("--audience", default="待确认", help="目标受众")
    parser.add_argument("--goal", default="待确认", help="本次目标")
    parser.add_argument("--tone", default="真实、具体、不夸张", help="语气")
    parser.add_argument("--count", type=int, default=None, help="生成数量")
    parser.add_argument("--format", choices=["md", "json"], default="md", help="输出格式")
    parser.add_argument("--out", type=Path, help="写入文件")
    args = parser.parse_args()

    if len(args.brief.strip()) < 8:
        print("ERROR brief 太短，至少写清受众、问题、证据或约束", file=sys.stderr)
        return 2
    if args.count is not None and not 1 <= args.count <= 50:
        print("ERROR count 需在 1–50 之间", file=sys.stderr)
        return 2

    args.subtype = args.subtype or DEFAULT_SUBTYPE[args.theme]
    if args.subtype not in SUBTYPES[args.theme]:
        print("ERROR 不支持的 subtype: " + args.subtype, file=sys.stderr)
        print("可选: " + ", ".join(SUBTYPES[args.theme]), file=sys.stderr)
        return 2

    prompt = BUILDERS[args.theme](args).strip() + "\n"
    if args.format == "json":
        payload = {
            "theme": args.theme,
            "subtype": args.subtype,
            "tool": args.tool,
            "platform": args.platform,
            "prompt": prompt,
            "checklist": CHECKLIST,
        }
        output = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    else:
        output = prompt
        output += "\n## 人工验收\n"
        output += "\n".join("- [ ] " + item for item in CHECKLIST) + "\n"

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output, encoding="utf-8")
        print("wrote " + str(args.out))
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
