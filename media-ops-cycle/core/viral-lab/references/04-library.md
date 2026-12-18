# 04 · 题材库（Topic Library）

> 题材库 = 账号画过 / 在做 / 已发 / 退役的所有题目的单一事实源：`../library/topics.json`。库越厚，画题时能查到的去重依据、可复用的高表现组合、以及明确没画过的缺口就越多。

## 一、状态机

```text
candidate ──（选定进制作）──▶ in-production ──（发布）──▶ published
    │                              │                          │
    └───────────（放弃/过期）───────┴──────▶ retired ◀────────┘（复盘后退役）
```

- `candidate`：画题产出、已评分、未开工。
- `in-production`：已选定，进入某平台工作项与制作。
- `published`：已发布（回填发布时间与数据）。
- `retired`：放弃、过期或复盘后不再做（lessons 写原因）。

## 二、条目字段（topic-library-entry.json）

| 字段 | 说明 |
|---|---|
| `id` | `tp-<YYYYMMDD>-<NNN>`，`library add` 自动生成 |
| `title` | 最终选题标题（≤30 字，带承诺） |
| `status` | candidate / in-production / published / retired |
| `platforms` | 适用平台数组（bilibili/douyin/xiaohongshu/weixin/kuaishou） |
| `archetype` | 题材模型 id（如 `topic.tutorial`），用于统计覆盖 |
| `pillar` | 内容支柱（如 AI效率工具） |
| `audience` / `pain` / `promise` | 目标观众 / 痛点 / 承诺 |
| `evidence` | 证据素材数组（实测、录屏、账单…） |
| `model_combo` | 画题时的七维组合码（竖线分隔，末尾含 `craft.*`） |
| `source_teardowns` | 参考过的拆解记录 id 数组 |
| `score` | topic_score 分数（只排序） |
| `performance` | 发布后数据（views / likes / favorites / comments，可多轮更新） |
| `lessons` | 复盘结论数组（成功可复用点、失败原因、退役原因） |
| `notes` | 备注（文档位置、待补素材等） |
| `created_at` / `updated_at` / `published_at` | ISO 日期 |

## 三、常用命令

```text
# 列出 / 检索
python3 scripts/viral_lab.py library list
python3 scripts/viral_lab.py library list --platform bilibili --status candidate
python3 scripts/viral_lab.py library search --query "年终述职"

# 入库（从画题 brief 取第 1 个候选；标题必须是最终定的）
python3 scripts/viral_lab.py library add --from-brief <ws>/brief.json --pick 1 --title "最终标题" --score 86

# 手工入库
python3 scripts/viral_lab.py library add --title "..." --platform bilibili --archetype topic.tutorial --pillar "AI效率工具" --audience "..." --pain "..." --promise "..." --combo "hook.pain-point|structure.tutorial-step|emotion.relief|topic.tutorial|package.number-title|interaction.checklist-share|craft.steady-subtitle"

# 更新状态 / 数据 / 复盘
python3 scripts/viral_lab.py library update tp-20261214-002 --status in-production
python3 scripts/viral_lab.py library update tp-20261214-002 --status published --views 1200 --likes 80 --favorites 45 --comments 12 --lesson "清单式结尾收藏率明显高"
python3 scripts/viral_lab.py library update tp-20261214-004 --status retired --lesson "段子形式与账号人设不符，暂停"

# 统计与缺口
python3 scripts/viral_lab.py library stats
python3 scripts/viral_lab.py library gaps --platform bilibili
```

## 四、去重规则

- 相似度口径：标题字符二元组 Jaccard 相似度（忽略标点空白）。
- `library add` 默认拒绝与库中条目相似度 ≥ 0.55 的重复题；确要新增需换角度 / 换人群 / 换证据，或在 `--notes` 写明升级点并用 `--allow-duplicate`。
- `forge` 画题时会自动列出最相近的 3 条旧题并给出相似度；相似度 ≥ 0.45 标「疑似相近」需人工确认。
- 旧题翻新（年度更新、系列第 2 期）不是重复：在标题与 `notes` 里写清「第 N 期 / 2027 更新」。

## 五、让题材库变强的增长机制

1. **每轮画题至少新增 1 条 candidate，或明确说明「本轮不新增，只复盘旧题」**。
2. **发布后 24 小时 / 7 天回填数据**：`library update <id> --status published --views ... --lesson ...`；数据只来自己方后台或公开只读接口。
3. **每条已发题至少写 1 条 lesson**：有效的钩子 / 结构 / 包装是哪一维，哪一步掉链子；失败更要写。
4. **每月看一次 `library stats` + `library gaps`**：
   - 覆盖缺口（没画过的题材模型）→ 下一轮画题优先补；
   - 哪个题材 / 平台组合反复高表现 → 形成账号自己的「成功配方」；
   - 连续低表现或过期的题 → `retired` 并写原因。
5. **模型库联动**：`library stats` 里 published 选题的 `model_combo` 是组合有效性的长期证据；与 `teardown-learn` 的 validated 模型互相印证。
6. 库只追加与更新，不删除历史条目（退役用状态表示），保证复盘时可追溯。

## 六、维护边界

- 纯 JSON 文本，随技能版本一起管理；不要写账号、口令、Cookie、Token、未公开数据。
- 数据可来自：已发布内容后台数据、公开只读接口、Owner 导出；不编造数字。
- 换平台复用同题时：`platforms` 追加平台，并在 `notes` 记「同题跨平台分发」；平台各自的标题/包装仍按平台模块重做。
