# 02 · 成功逻辑与模型库（Models）

> 模型库是「成功逻辑」的唯一事实源：`../models/success-models.json`。拆解负责喂证据，画题负责取零件。

## 一、什么是成功逻辑模型

一条爆款能成，往往是若干可复用手法叠加的结果。模型库把这些手法按**七个维度**拆开，每个模型是一张带证据的「零件卡」：

- `hook` 钩子：前 3 秒 / 前 30 秒靠什么留住人
- `structure` 结构：中段靠什么推进
- `emotion` 情绪：调动观众哪种情绪
- `topic` 题材：属于哪种被验证过的题材原型
- `package` 包装：标题与封面用什么形式承诺结果
- `interaction` 互动：弹幕 / 评论 / 分享靠什么触发
- `craft` 成片手艺：同样的内容靠什么拍得/剪得/配得不死板（选角一致、稳定字幕、情绪化配音、声音层次、镜头节奏、反应拍）

「成功逻辑」= 一个被 ≥3 位不同创作者样本验证过的**模型组合**（如 反常识钩子 × 红黑榜 × 焦虑→释然 × 避坑题材 × 数字标题 × 站队互动 × 稳定字幕）。

## 二、模型卡字段（success-models.json 的单个 model）

```json
{
  "id": "hook.counter-intuitive",
  "dimension": "hook",
  "name": "反常识开场",
  "definition": "先抛出一个与常识相反的判断，制造认知缺口，再用内容兑现。",
  "formula": "你以为{常见做法}，其实{相反结论}。",
  "fit": "存在明确、可证伪的大众误区，且手上有证据能推翻。",
  "risk": "为反而反、无证据会被评论区反噬。",
  "platforms": ["bilibili", "douyin", "xiaohongshu", "weixin", "kuaishou"],
  "confidence": "seed",
  "status": "active",
  "evidence": [],
  "distinct_creators": 0,
  "evidence_count": 0,
  "created_at": "2026-12-14",
  "review_by": "2027-01-14"
}
```

- `id` 规则：`<维度>.<英文短横线 slug>`，如 `hook.counter-intuitive`；维度必须与 `dimension` 一致。
- `formula` 是句式参照，不是成句；`fit` 写适用条件，`risk` 写失效/翻车条件，画题时必须读。
- `evidence` 由 `viral_lab.py learn` 自动追加：`{"teardown_id": "...", "creator": "..."}`，不要手填假证据。

## 三、置信状态与验证门槛

| 状态 | 含义 | 来源 | 怎么用 |
|---|---|---|---|
| `seed` | 经验假设 / 基线方法论 | 平台 playbook 与公开方法论沉淀 | 只作提示，不能说「已验证」 |
| `candidate` | 1–2 位不同创作者的拆解命中 | `learn` 自动升级 | 可做小规模试验，别当主推依据 |
| `validated` | ≥3 位不同创作者的拆解命中 | `learn` 自动升级 | 画题主推；组合优先取用 |
| `deprecated`（status） | 过期、反例变多、平台规则变化 | 人工退役 | 不再用于组合 |

- 门槛铁律：**同一模型需在 ≥3 位不同创作者（creator 去重）的拆解样本中命中**，才算 validated；同一创作者的多条视频只算 1 位。
- `learn` 每次都从拆解记录重算 `evidence_count` 与 `distinct_creators`（幂等，可重复跑）；改状态在报告里写「旧 → 新」。
- 复核：每张模型卡有 `review_by`（默认建卡后 30 天）；到期在下一轮选题前复核是否仍成立，失效则 `status` 置 `deprecated`。

## 四、新增 / 修改模型

```text
python3 scripts/viral_lab.py model-add --id hook.new-slug --dimension hook --name "名称" --definition "定义" --formula "句式" --fit "适用条件" --risk "风险" --platforms "bilibili,douyin,xiaohongshu,weixin,kuaishou"
```

- 新模型先以 `seed` 登记，来自 1 条拆解的线索不会直接 validated；走完证据门槛才算数。
- 也可直接编辑 `success-models.json`，但必须跑 `viral_lab.py models` 与 `python3 scripts/selftest.py` 确认结构合法。
- 命名用行为描述，不用单个案例（写「反常识开场」不写「某某视频式开场」）。
- 不把个案当规律：一个 UP 主的习惯不是模型；找不到第 2、3 个创作者样本就保持 candidate。

## 五、学习命令

```text
# 先校验单条拆解记录
python3 scripts/viral_lab.py validate <record.json>

# 汇总一个目录下的拆解记录（默认只出报告不落盘）
python3 scripts/viral_lab.py learn --records <teardowns> --write --out <ws>/learn-report.md
```

学习报告包含：有效/跳过记录数、涉及创作者数、命中模型表（命中次数 / 不同创作者 / 状态变化）、新晋 validated 列表、未登记模型提示（需要先登记或改用已有 id）。

## 六、读模型库的顺序（画题前）

1. 先看 `viral_lab.py models --confidence validated`：这些是当前最可靠的零件；
2. 再看同维度其他 `candidate` 做试验；
3. `seed` 只当作提醒，不把 seed 包装成「已验证经验」写进脚本或对外文案；
4. 每个模型都要读 `fit` 与 `risk`，不满足适配条件就换，不硬凑。
