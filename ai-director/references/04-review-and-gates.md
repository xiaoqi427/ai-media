# 04 · 自动审片、评分维度与返工闭环

## 1. 工具与命令

`scripts/director_review.py` 只读审片，不联网、不改片：

```bash
python3 scripts/director_review.py \
  --timeline <broll.json> \
  --plan <director-plan.json> \
  --signal <signalstats.txt> \
  --subtitle-source <src/Broll.tsx> \
  --genre comedy --stage draft --min-score 80 \
  --json-out <review.json>
```

- `--timeline`：含 `scenes`/`cues` 的时间轴 JSON（如 `broll.json`）。
- `--plan`：导演计划 `director-plan.json`；终审必填。
- `--signal`：`ffmpeg -i <video> -vf "fps=10,signalstats,metadata=print:file=signals.txt" -an -f null -` 的输出；终审必填。
- `--subtitle-source`：可选，传字幕组件源码；工具检查是否含续显实现（`subtitleCueAt` 或 hold 标记）。
- `--genre comedy|general`：默认 `comedy`，启用笑点密度/多样性/动作硬门槛。
- `--stage draft|final`：draft 允许 AI 占位与未完成计划；final 要求真人/授权配音、计划、亮度信号。
- 退出码：`0` PASS；`1` NEEDS_WORK；`2` 输入错误。

## 2. 五个评分维度（总分 100）

| 维度 | 分值 | 怎么算 |
|---|---|---|
| 字幕稳定 | 20 | 可读 cue 空档/动作 cue 是否续显；有 `--subtitle-source` 时核对源码含续显实现；空档总计作为指标 |
| 亮度稳定 | 20 | `signalstats` YAVG 帧间差：≥8 / ≥15 次数与最大跳变；<8 且少跳变得满分 |
| 视觉喜剧 | 25 | 每个 beat 的 `visibleAction` 是否可执行（动作动词）+ 笑点密度（个/分钟）+ `gagType` 种类数 |
| 配音表演 | 15 | `voice.source`：真人 15 / 授权配音 13 / AI 占位 4 / 缺失 0；每句是否有意图与停顿只做提示 |
| 节奏/声音/选角 | 20 | 反应拍比例、SFX 覆盖、镜头跨度是否过长（10）；同角色是否只有一张演员脸（10） |

## 3. 硬 blocker

只要出现任一 blocker，`verdict = NEEDS_WORK`，与总分无关：

1. **字幕**：`--subtitle-mode strict` 且存在可读 cue 空档；或传了 `--subtitle-source` 但源码没有续显实现；或全片无可读字幕。
2. **亮度**：`jumps_ge_15 > 2` 或 `max_jump >= 25`（硬切亮度跳变会让静止字幕看起来在闪）。
3. **视觉动作**：`--genre comedy` 时任一 beat 的 `visibleAction` 为空或只含 UI/文字行为（聊天框/面板/字幕/播放素材），没有动作动词。
4. **笑点密度**：`gags_per_min < 1.5` 或总笑点 < 3；片长 ≥45s 时 `distinct_gag_types < 3`。
5. **反应拍**：`reaction` 覆盖的 beat 比例 < 0.5。
6. **终审配音**：`--stage final` 且 `voice.source = ai_placeholder` 或缺失。
7. **选角**：同一角色绑定多个 `actorClip`。
8. **终审材料**：`--stage final` 缺 `--plan` 或 `--signal`。

## 4. 返工闭环（最多 3 轮）

```
draft 审片 → 修 blocker → 改片/重渲 → 抽帧 OCR/黑帧/响度 → draft 复跑
→ 真人配音就位 → final 审片 → PASS → 交 Owner 一页交付
```

- 每轮只修 blocker 与 major warning：常见顺序 = 字幕续显 → 亮度匹配/减少硬切 → beat 加可见动作/笑点 → 反应拍与声音 → 配音来源。
- 改片后必须重跑同一命令；不要只改 plan 刷分（`visibleAction` 必须和成片一致）。
- 连续 3 轮仍 NEEDS_WORK：停止无意义重渲，把「已修/仍失败/需要 Owner 什么」发给 Owner。
- v3 实测教训（2026-12-15）：字幕关闭态本身不是唯一闪烁源；脚素材硬切导致亮度跳变，必须用 `signalstats` 一起看。当前实现见 `feel-and-sound.md` 第 2 节续显规则。

## 5. 评分卡字段（交给 Owner）

见 `templates/review-scorecard.md`：verdict、总分、五维分、blocker 0、top 3 笑点时间码、配音来源、素材许可状态、未解决风险、下一步。
