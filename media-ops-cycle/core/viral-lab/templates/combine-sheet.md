# 模型组合配方卡（combine 产出解读）

> `viral_lab.py combine` 生成同结构的卡片；本文件说明怎么读、怎么筛。

- 平台：<bilibili | douyin | xiaohongshu | weixin | kuaishou>
- 约束（固定的维度）：<如 --topic topic.tutorial>
- 随机种子：<rng-seed>
- 候选组合数：<3–5>

## 一、组合总览

| 编号 | 钩子 | 结构 | 情绪 | 题材 | 包装 | 互动 | 成片手艺 |
|---|---|---|---|---|---|---|---|
| C1 | | | | | | |

## 二、逐条适配检查（每维读 fit / risk，不适配就废）

### C1 · <组合名>

- 组合码：`hook.x|structure.y|emotion.z|topic.a|package.b|interaction.c|craft.s`
- 钩子条件是否满足：<是/否 + 依据>
- 结构是否撑得起题材：<是/否 + 依据>
- 情绪是否自然：<是/否 + 依据>
- 包装会不会标题党：<是/否 + 依据>
- 互动是否有具体触发问题：<是/否 + 依据>
- 成片手艺是否可落地：<字幕稳定/选角一致/声音层次/镜头节奏 是否可执行>
- 结论：<保留进 forge / 淘汰 + 原因>

## 三、进入画题

- 选定组合：<C1 / C2>
- 下一步：`viral_lab.py forge --platform <平台> --seed-topic "..." --hook <id> ... --out brief.md --record brief.json`
