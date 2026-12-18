# 03 · 组合与画题（Topic Forge）

> 画题 = 约束 × 模型组合 × 题材库记忆。组合产出「配方」，画题把配方变成能拍、能证、能过的选题卡。

## 一、画题输入（约束六件套）

| 约束 | 说明 | 来源 |
|---|---|---|
| 平台 | bilibili / douyin / xiaohongshu / weixin / kuaishou | 本轮发布计划 |
| 内容支柱 | 账号的固定栏目方向 | 定位卡 / 平台配置 |
| 目标观众 | 具体到一类人（不是「所有人」） | 账号定位 |
| 痛点 | 观众正在经历的具体麻烦 | 拆解 / 评论 / 搜索 |
| 承诺 | 看完能得到的具体结果 | 选题卡要兑现的 |
| 证据 | 能拿出来的实测、录屏、账单、数据 | 只能是真实可做的 |

约束缺一项就先补齐或写 `<待填>`，不要用「万能选题」蒙混。证据边界决定承诺上限：**没有证据，就不写那个承诺**。

## 二、组合规则（combine）

- 七个维度各取 1 个模型：`hook × structure × emotion × topic × package × interaction × craft` → 一条组合码：
  `hook.counter-intuitive|structure.red-black-list|emotion.anxiety-relief|topic.pitfall-list|package.number-title|interaction.stance|craft.steady-subtitle`
- 平台过滤：只取 `platforms` 包含目标平台的模型。
- 可固定某一维（`--hook`、`--structure`、`--emotion`、`--topic`、`--package`、`--interaction`、`--craft`），其余维度随机组合；`--rng-seed` 固定可复现。
- 一次 3–5 条候选即可；**每维都要过适配检查**（读模型的 `fit` 与 `risk`）：
  - 钩子能不能兑现？→ 不能就换钩子
  - 结构撑不撑得起这个题材？→ 撑不起就换结构
  - 情绪是不是硬煽？→ 是就换情绪
  - 包装句式会不会「标题党」？→ 会就换包装
  - 互动设计有没有可参与的具体问题？→ 没有就换互动
- 不适配的组合直接废掉，宁缺毋滥；不要为了凑数把七个模型硬拼。

命令：

```text
python3 scripts/viral_lab.py combine --platform bilibili --count 5 --rng-seed 7 --out <ws>/combine.md
python3 scripts/viral_lab.py combine --platform douyin --topic topic.tutorial --count 3
```

## 三、画题命令与产出

```text
python3 scripts/viral_lab.py forge --platform bilibili --seed-topic "AI 写年终述职" --pillar "AI效率工具" --audience "年底要写述职的职场人" --pain "写出来像流水账、一眼AI味" --promise "30 分钟交稿：3 步 + 5 个提示词" --evidence "真实演示录屏" --evidence "虚构数据样例" --count 3 --rng-seed 7 --out <ws>/brief.md --record <ws>/brief.json
```

产出 `templates/topic-brief.md` 结构的选题卡（每组合 1 张），自动带：模型组合与适配检查、标题方向（包装模型的句式参照）、前 3 秒钩子方向、结构骨架、风险与合规提示、**题材库去重检查**。带 `<待填>` 的槽位（标题候选、时间轴、证据清单、评分）由执行者补齐；**不要原样交出去**。

## 四、选题卡合格线（逐项打勾才进评分）

- [ ] 一句话说清**目标观众 + 痛点 + 承诺 + 证据从哪来**
- [ ] 承诺能被拿到的证据兑现（不是「大概有用」）
- [ ] 差异化：和题材库里最相近的旧题相比，角度 / 证据 / 结论至少有一处升级
- [ ] 标题方向具体、≤30 字（B站可参考 `platforms/bilibili/references/03-packaging.md` 的标题与封面规范），不夸张、不承诺做不到的事
- [ ] 钩子句能在 3 秒内说完；结构骨架里没有「水」的时间段
- [ ] 无合规红线（极限词、AI 声明、第三方打码等按平台模块与 `core/compliance/lint.py`）
- [ ] 去重检查已过：与题材库最高相似度 < 0.55，或已写明升级点

## 五、评分与入库

1. 用平台模块 `topic_score.py` 对候选选题打分（需要 1–5 分的维度评分输入），分数只做排序，不替代判断。
2. 选定 1 个进制作，入题材库：

```text
python3 scripts/viral_lab.py library add --from-brief <ws>/brief.json --pick 1 --title "最终标题" --score 86
```

3. 其余候选可保留为 `brief.md` 里的备选，不入库，避免污染题材库。
4. 发布后用 `library update` 回填状态与数据（见 `04-library.md`）。

## 六、反模式

| 反模式 | 表现 | 替代做法 |
|---|---|---|
| 模型堆砌 | 七个模型互相打架、硬凑 | 逐维过 `fit`；不适配就废组合 |
| 为反常识而反常识 | 没有证据却写「你以为…其实…」 | 换 `hook.data-shock` / `hook.pain-point` |
| 承诺大于证据 | 标题说「30 分钟」，实际没有演示 | 降承诺或先补证据素材 |
| 旧题重画 | 和题材库里的旧题几乎一样 | `library search` 后换角度、换人群或换证据 |
| 一上来就写逐字稿 | 还没定承诺与证据就动笔 | 先选题卡 → 评分 → 再进 `draft` |
