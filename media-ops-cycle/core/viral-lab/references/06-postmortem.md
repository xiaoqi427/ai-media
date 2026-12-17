# 自有视频复盘诊断：五层漏斗、阈值与处方

> viral-lab 第 6 步：发布后的复盘诊断。拆解别人（第 1–4 步）与诊断自己（第 5 步）共用一套模型库：诊断把漏点直接映射到 validated 模型，产出下一轮处方。

## 为什么需要它

- 没数据的复盘容易变成「我觉得」：播放低到底是没进池、封面没人点、开头留不住，还是内容没人互动？每一层的修法完全不同。
- 小账号的数据天然是小样本：**不拿行业爆款绝对值吓自己**，只按漏斗定位最先漏的一层，一轮只改一个变量。
- 诊断结果要能回灌题材库（lessons/performance），否则下一条还是凭感觉。

## 输入：`viral-postmortem.v1`

模板：`templates/postmortem.json`。字段：

| 字段 | 说明 |
|---|---|
| `schema_version` | 固定 `viral-postmortem.v1` |
| `id` / `title` | 复盘 ID 与主标题 |
| `avoid_in_title` | 需避免出现在标题里的旧品牌/内部栏目词（可选） |
| `video.duration_sec` | 成片时长（秒） |
| `video.hook_text` | 前 3 秒实际说的第一句/前两秒字幕（可选） |
| `video.model_combo` | 本片原本想用的模型组合（对照用，可选） |
| `video.has_real_demo` | 是否有一手实测证据（录屏/账单/报错/前后对比） |
| `video.has_human_presence` / `video.ai_voice` | 是否有真人出镜/真人声线；是否 AI 配音 |
| `video.has_interaction_cta` / `video.has_pinned_comment` | 是否有互动 CTA / 置顶清单 |
| `account.followers` / `account.history_median_views` / `account.notes` | 账号背景（可选，显示用，不参与打分） |
| `platforms.<平台>` | 只填**已有真实数据**的平台：`views` 必填；`likes/comments/shares/favorites/follows/coins/danmaku`；`cover_ctr`（封面点击率 %）、`avg_view_ratio`（平均播放占比/平均播放时长百分比）、`avg_view_time_sec`（平均播放时长秒数，缺占比时自动折算）、`two_sec_bounce`（2 秒跳出率 %）、`three_sec_rate`（3 秒完播率 %）、`complete_rate`（整条完播率 %）；`self_comments`（自己的评论数，会从评论率里扣掉）；`title`/`duration_sec`/`checked_at` |

指标别名兼容：`plays/reads` → views，`favs/collects` → favorites，`avg_play_ratio` → avg_view_ratio，`three_sec_completion_rate`/`3s_completion_rate` → three_sec_rate，`avg_play_time_sec`/`avg_watch_time_sec` → avg_view_time_sec 等。百分比一律填 `10.19` 表示 10.19%。**还没数据的平台不要写进 platforms**（例如定时未生效）；写进去会被校验拒绝。

## 五层漏斗与判定

```text
分发（views） → 点击（cover_ctr） → 停留（avg_view_ratio / two_sec_bounce）
  → 互动（like/comment/share/fav rate） → 关注（follow rate）
```

| 层 | 指标 | 默认参考线（benchmarks.json 0.1） | 主要漏点含义 |
|---|---|---|---|
| 分发 | views | 冷启动参考线 500（B站/小红书/微信 300；严重 = 参考线的 20% 以下） | 还没进有效流量池：先查违规/标签/选题过宽，不要盲目加更 |
| 点击 | cover_ctr | 4%（抖音 3%、小红书 5%）；0% 即严重 | 封面/标题没有点击理由 |
| 停留 | three_sec_rate | 50%（微信 45%）；0% 或低于一半为严重 | 前 3 秒没给结果/冲突/画面，或封面、首帧、第一句不是同一个承诺；**与总时长无关** |
| 停留 | avg_view_ratio | 30%（抖音/微信 25%）；低于一半为严重 | 前 3 秒没兑现 / 节奏慢 / 中段没新信息；缺占比时用 avg_view_time_sec ÷ 时长折算 |
| 停留 | two_sec_bounce | 50%（抖音 55%），越低越好 | 首帧与封面不匹配、开头太慢 |
| 停留 | complete_rate | 20%（avg 缺失时兜底） | 内容撑不住时长；与 three_sec_rate 一起看两段漏斗 |
| 互动 | like_rate | 3% | 观点不认同/不喜欢 |
| 互动 | comment_rate | 0.3%（`self_comments` 会扣掉） | 没有可讨论的话题或提问 |
| 互动 | share_rate | 0.5%（微信 0.3%） | 没有社交货币 |
| 互动 | fav_rate | 1%（B站/小红书 2%，微信 0.5%） | 没有可复用的清单/干货 |
| 关注 | follow_rate | 0.3% | 没有系列承诺/人设/关注理由 |

### 3 秒两段漏斗（微信 / 抖音优先看）

`three_sec_rate` 与 `complete_rate` 同时存在时，`diagnose.py` 自动按每 100 次播放拆成四段：

| 段 | 公式 | 含义 |
|---|---|---|
| 3 秒前流失 | `100 − three_sec_rate` | 封面/首帧/第一句没有立刻给出结果、冲突或反差 |
| 3 秒后流失 | `three_sec_rate − complete_rate` | 前 3 秒留住了，但中段没有持续给新信息/证据 |
| 整条看完 | `complete_rate` | 完整看完的比例 |
| 3 秒后条件完播 | `complete_rate ÷ three_sec_rate × 100` | 熬过前 3 秒的人里，有多少看完 |

读法：**3 秒完播低先修前 3 秒，不要先砍时长**——3 秒完播与总时长无关，缩短视频不会让开头更快给结果；先改首帧、第一句、封面与首帧一致性（预告/慢热开场直接删），再对比下一条的 3 秒完播与条件完播。如果 3 秒过线、条件完播仍低，再看平均播放时长，压缩中段没有信息增量的段落。

**阈值只是内部经验起点，不是平台官方标准**（见 `models/benchmarks.json` 的 note）。积累到 5 条以上后，用自己账号近 10 条的中位数覆盖：`platform_overrides.<平台>.<字段>` 写自己的数。

### 评分

- 每个有数据的维度：`分数 = min(100, 指标值 / (参考线 × 2) × 100)`（达到参考线 2 倍 = 100）。
- 互动分 = 点赞/评论/转发/收藏四个率的分数平均。
- 综合分 = 包装 25% · 停留 30% · 互动 30% · 关注 15%（缺数据的维度不参与，权重重新归一）。
- 结论：`≥70 可放大` / `45–69 可迭代` / `<45 需重做`。
- 分发（views）不进入内容分，只作为「流量池状态」单独报告：播放没进池时，内容分只作方向参考。

### 内容与包装自检（不需要平台后台数据，发布前就能查）

- 标题：>24 字；含 `第 N 期` / `·xx 01` 类内部栏目编号；含 `avoid_in_title` 里的旧品牌/内部词；无数字；含 `盘点/合集/大全/总结/指南` 且无具体结果数字；堆 `刷屏/炸裂/震惊/必看/封神` 等热词却没有数字。
- 钩子：以 `大家好/我是/今天聊聊` 开头；钩子文本 >60 字；前 10–15 秒没有第一个具体结果/工具/步骤。
- 内容：`has_real_demo=false`；`ai_voice=true` 且 `has_human_presence=false`；没有互动 CTA；没有置顶评论。时长不单独作为扣分项（4–5 分钟不是问题，问题是内容质量和前 30 秒留存）。

## 输出与处方

- `scripts/diagnose.py <review.json>` 输出 Markdown 报告（`--out` 写文件；`--json` 输出结构化结果）。
- 报告结构：平台数据漏斗表 → 主要漏点（按严重度与漏斗顺序）→ 包装与内容自检 → 处方（每条带 validated 模型 id）→ 下一条实验 → 数据缺口。
- 处方键：`distribution_low` / `packaging_low` / `three_sec_rate_low` / `retention_low` / `two_sec_bounce_high` / `no_real_demo` / `ai_voice_no_human` / `engagement_low` / `follow_rate_low`。`three_sec_rate_low` 的处方是「先修前 3 秒：3 秒完播低与总时长无关，不要先砍时长」。
- 处方里的模型来自 `models/success-models.json`，显示置信度与证据数；模型库升级后自动跟随。

## 命令速查

```text
python3 scripts/diagnose.py <ws>/review-xxx.json --out <ws>/postmortem.md
python3 scripts/diagnose.py <ws>/review-xxx.json --json --out <ws>/postmortem.json
```

## 实战样例（脱敏）

- 低表现样本的典型漏点顺序：分发没进池 → 封面/首屏 0 点击 → 前 30 秒流失（4 分钟左右的片子平均播放占比 10% 上下，人均只看 30 秒左右）→ 互动与关注几乎为 0；常见放大器是标题带旧品牌/栏目号/泛词、AI 配音无真人、缺一手实测证据。
- 处方：**保留 4–5 分钟也可以，不靠缩短时长当解法**；结果型封面 + ≤18 字数字标题；0–3 秒给结果；每 15–20 秒有新信息/证据/反转；补真录屏、真数据、前后对比；真人声线；结尾二选一/站队 + 置顶清单；没有实测就别写「实测」；连续记录回填题材库。
- 3 秒漏斗示例：3 秒完播率 32%、整条完播率 5% → 每 100 次播放：3 秒前流失 68、3 秒后流失 27、看完 5；3 秒后条件完播 ≈15.6%。3 秒前流失占大头时，先改首帧、第一句和封面一致性，保持总时长做对照；不要先砍时长。
- 多条对照时看共性：封面/首屏没给点击与停留理由、同一条内容反复删了重发清零冷启动，都比时长更常见。

## 边界

- 只诊断**自己的**视频；数据来自平台后台或 Owner 导出，只读；不抓取他人私有数据、不编造、不选择性展示。
- 不下「因果定论」：报告写的是「漏点 + 下一轮单变量实验」，结论要靠下一条真实数据验证。
- 数据缺口照实写（例如 B站/视频号没提供封面点击率就不给包装分），不用猜值补分。
- 诊断不触发任何发布/修改动作；改标题/封面需 Owner 授权。
