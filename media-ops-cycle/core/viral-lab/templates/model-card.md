# 成功逻辑模型卡 · <dimension>.<slug>

- 模型 id：<维度>.<英文短横线 slug>
- 维度：<hook | structure | emotion | topic | package | interaction | craft>
- 名称：
- 定义（一句话）：
- 句式 / 配方：
- 适用条件 fit：
- 风险 / 反例 risk：
- 适配平台：
- 证据来源（teardown id + 创作者）：
- 不同创作者数：
- 置信状态：<seed | candidate | validated>
- 建立日期 / 复核日期：

## 登记方式（二选一）

```text
python3 scripts/viral_lab.py model-add --id <维度>.<slug> --dimension <维度> --name "名称" --definition "定义" --formula "句式" --fit "适用条件" --risk "风险" --platforms "bilibili,douyin,xiaohongshu,weixin,kuaishou"
```

或直接编辑 `../models/success-models.json`，再跑 `python3 scripts/selftest.py` 确认结构合法。

## 升级规则

- 新模型以 `seed` 建立，只是假设；1–2 位创作者拆解命中 → `candidate`；≥3 位不同创作者命中 → `validated`（由 `viral_lab.py learn` 自动计算，不手改）。
- 到期复核不成立 → `status` 置 `deprecated`，并在 `lessons` 里写明原因。
