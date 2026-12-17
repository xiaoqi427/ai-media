# 发布与自动化流水线（实战版）

> 主题对应：发布技巧、购物车与直播的发布前段。浏览器字段、AI 声明、双封面、回执按 2026 平台规则补充；入口会变化，以当前创作者中心为准。

## 边界

- 自动化做到「待发布包 + 页面填写」，**不点最终发布**。
- 发布前必须由 Owner 明确授权：哪条内容、哪个账号、什么时间。
- 不保存账号、口令、Cookie、Token；登录态由 Owner 自己的 Chrome 维护。
- 不投 DOU+、不买量、不刷数据。

## 一键准备（横屏成片 → 竖屏待发布包）

```
python3 tools/douyin-prep.py \
  --package <内容工作区>/douyin/<item> \
  --source <横屏成片>.mp4 \
  --title-file <标题>.txt \
  --desc-file <简介>.txt \
  --topics 'AI工具,效率工具,AI提效,红黑榜,打工人' \
  --overlay <1080x1920 透明角标>.png \
  --cover-at 40 \
  --cover-4x3 <4:3 横版封面>.jpg \
  --confirm
```

产出：

- `export/<日期>-vertical.mp4`：1080×1920，30fps，H.264/AAC，`+faststart`。
- `assets/cover.jpg`：1080×1920。
- `assets/cover-3x4.jpg`：1080×1440。
- `assets/cover-4x3.jpg`：1440×1080（提供 `--cover-4x3` 时）。
- `assets/title.txt`、`assets/desc.txt`：压成单行的标题与简介，供浏览器填写。
- `assets/vertical-report.json`：竖转工具的探测摘要。
- `publish-plan.json`：标题、简介、话题、文件、声明、门禁、格式检查、下一步命令。

不加 `--confirm` 不会写文件；只看计划用 `--dry-run`，它只打印计划与 ffmpeg 命令。竖转固定复用深库的 `douyin-vertical.py`，不提供改路径参数，避免误用别的脚本。

`publish-plan.json` 已存在时工具会拒绝写入，避免覆盖人工改过的计划；换一个 package，或先人工处理旧计划。工具会校验分辨率、编码、帧率、音轨与三张封面，不合格时 `gates.format` 为 `fail`，退出码 3。

## 流水线步骤

### 1. 横转竖

- 模糊背景 + 居中横屏，保留完整画面与内嵌字幕。
- 默认前景 1080×608，居中放在 y=656；背景压暗、降饱和。
- 没有角标就省略 `--overlay`。
- 详细 ffmpeg 参数见 `../../media-ops-cycle/platforms/douyin/references/08-vertical-publish.md`。

### 2. 抽帧与双封面

- `--cover-at` 选人物表情稳定、没有半句话字幕、没有转场糊帧的一秒。
- 3:4 从 1080×1920 居中裁 1080×1440；4:3 从已有横版封面等比放大并居中裁 1440×1080。
- 封面小尺寸检查：手机上能否一眼读出 3–6 个字。

### 3. 上传

```
node ../../media-ops-cycle/platforms/douyin/tools/douyin-publish.mjs \
  upload --file <竖屏成片>.mp4 --confirm --shot upload.png
```

- 连接 Owner 已登录的 Chrome（CDP 9222），复用创作者中心标签页。
- 等待编辑页出现标题/简介后继续；大文件转码需要时间。

### 4. 填标题与简介

```
node ../../media-ops-cycle/platforms/douyin/tools/douyin-publish.mjs \
  fill --title-file <标题>.txt --desc-file <简介>.txt --confirm --shot filled.png
```

- 标题 30 字内；简介 1000 字内。
- 简介先写成一行，避免平台把多行合并后出现 `*`。

### 5. 加话题（官方芯片）

```
node ../../media-ops-cycle/platforms/douyin/tools/douyin-publish.mjs \
  topics --desc-file <简介>.txt \
  --topics 'AI工具,效率工具,AI提效,红黑榜,打工人' --confirm --shot topics.png
```

- 工具会重写简介并逐条点「#添加话题」、输入关键词、点建议芯片、按空格。
- 不要直接 `fill` 一串 `#`；那样往往只有最后一个变成真话题。
- 加完检查：话题是否都是芯片样式，简介是否被重复拼接。

### 6. AI 声明（人工）

1. 打开「作者声明」。
2. 选「内容由AI生成」。
3. 点包含该文字的 `label`，再点「确定」；点文字本身可能只关闭下拉。
4. 确认按钮旁显示「内容由AI生成」，页面出现「作者声明：内容由AI生成」。

AI 生成画面、配音、数字人必须声明；不声明被识别后处罚更重。

### 7. 双封面（人工）

- 3:4 必设；4:3 有就设。
- 横版提示「设置横封面获更多流量」时可以设；没有合适横版先「暂不设置」。
- 封面编辑器里有两个「完成」时，点封面编辑器内的那个，不要点发文助手的。
- 设置后看预览：主体是否居中、文字是否被 UI 遮挡。

### 8. 发布前核对

- 平台快速检测显示「作品未见异常」。
- 封面检测通过，3:4 与 4:3 都生效。
- 作者声明显示「内容由AI生成」。
- 标题、简介、话题与 `publish-plan.json` 一致。
- 视频时长、画幅、声音正常。

### 9. Owner 发布

- 由 Owner 点最终「发布」；工具不代点。
- 发布后立即回填回执。

### 10. 回执

`publish-plan.json` 之后补 `publish.json`：

```
{
  "status": "reviewing",
  "work_id": "<作品ID>",
  "url": "<公开视频链接>",
  "published_at": "<ISO 时间>",
  "ai_declaration": "内容由AI生成",
  "review_status": "审核中"
}
```

- 作品 ID 从内容管理卡片的 React fiber 属性读取；分享弹窗没有复制链接。
- 发布后内容管理可能仍显示旧的最新作品，刷新后恢复。
- 公开页复核标题、简介、发布时间、作者声明。

## 平台行为与故障处理

| 现象 | 处理 |
|---|---|
| 多行简介变成单行并出现 `*` | 平台行为；发布前写成一行，或接受 `*` 作分隔 |
| 超过 40 秒提示优先横屏 | 提示不是拦截；Owner 确认竖屏后继续 |
| 话题建议不出现 | 换更常见的关键词，等建议加载；不要留下生 `#` |
| AI 声明下拉点完就关 | 点 `label` 而不是文字 `span`，再点确定 |
| 两个「完成」按钮 | 点封面编辑器内的，别点发文助手 |
| 上传后页面还显示旧作品 | 刷新内容管理；不要重复上传 |
| 公开页播放器 00:00 | 平台转码中，稍后再看 |
| Chrome 连接失败 | 确认 Owner 的 Chrome 已用调试端口启动并登录；不猜密码、不接管账号 |

## 自动化分层

| 环节 | 级别 | 工具/人 |
|---|---|---|
| 横转竖、抽帧、双封面 | 自动 | `tools/douyin-prep.py` |
| 发布计划、命令、检查单 | 自动 | `tools/douyin-prep.py` |
| 上传、标题、简介、话题 | 半自动 | `douyin-publish.mjs`，每步 `--confirm` |
| AI 声明、双封面上传 | 人工 | 页面控件易误点 |
| 最终发布 | Owner | 工具不点 |
| DOU+、星图、商业合作 | Owner | 另行批准预算与目标 |

配置见 `config/automation.yaml`。

## 发布检查单

- [ ] 成片 1080×1920，30fps，H.264/AAC。
- [ ] 标题 30 字内，关键词前置。
- [ ] 简介一行，含 CTA 与 AI 声明。
- [ ] 话题 3–5 个，均为官方芯片。
- [ ] 3:4 与 4:3 封面已设。
- [ ] 作者声明「内容由AI生成」。
- [ ] 平台快速检测无异常。
- [ ] Owner 已授权发布。
- [ ] 回执字段准备齐全。
