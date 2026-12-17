# 自动化与工具边界

## 原则

- 自动化只做**本地、可复核、可回滚**的事。
- 不登录、不上传、不读写 Cookie/Token、不点最终发布。
- 登录态由 Owner 自己的微信/浏览器维护。
- 每一步都要有产物、有检查、有回执。

## 工具：weixin-prep.py

位置：`tools/weixin-prep.py`。依赖：本机 python3、ffmpeg、ffprobe。

### 视频号：video

源已是 1080×1920 竖屏时，加 `--source-vertical`：工具直接 remux 或等比转码，不再套“模糊背景 + 居中横屏”。

横屏 16:9 转 9:16 默认先跑 `tools/sph-vertical.py`（深色排版底 + 完整横屏，不裁切、不模糊）；本工具的 boxblur 横转竖只作兼容兜底。

```bash
python3 tools/weixin-prep.py video \
  --package <内容工作区>/weixin/<item> \
  --source <横屏成片>.mp4 \
  --title-file <短标题>.txt \
  --desc-file <描述>.txt \
  --topics 'AI工具,效率工具,AI提效' \
  --overlay <1080x1920 透明角标>.png \
  --cover-at 40 \
  --cover-4x3 <已有横版封面>.jpg \
  --confirm
```

产物：

- `export/<日期>-vertical.mp4`：1080×1920、30fps、H.264/AAC、faststart。
- `assets/cover-9x16.jpg`：1080×1920。
- `assets/cover-3x4.jpg`：1080×1440。
- `assets/cover-6x7.jpg`：1080×1260。
- `assets/cover-4x3.jpg`：1440×1080（可选）。
- `assets/title.txt`、`assets/desc.txt`：单行文本。
- `publish-plan.json`：标题、描述、话题、文件、声明、门禁、检查、下一步。

规则：

- 短标题 1–16 字；描述 1–1000 字；话题 2–3 个。
- 描述多行压成一行，避免平台显示星号。
- 写文件必须加 `--confirm`；只看计划用 `--dry-run`。
- 输出重名自动加 `-2`、`-3`，不覆盖旧成片。
- `publish-plan.json` 已存在时拒绝写入，避免覆盖人工修改。
- 转完后校验分辨率、编码、帧率、音轨与三版封面；不合格退出码 3。

### 公众号：article

```bash
python3 tools/weixin-prep.py article \
  --package <内容工作区>/weixin/<item> \
  --title-file <标题>.txt \
  --digest-file <摘要>.txt \
  --body-file <正文>.md \
  --cover <2.35:1 首图>.jpg \
  --confirm
```

产物：

- `assets/title.txt`、`assets/digest.txt`：规范化后的标题与摘要。
- `article-plan.json`：标题、摘要、正文字数、段落、图片、声明、门禁、检查、下一步。

规则：

- 标题 1–64 字；摘要 1–120 字；正文 1–20000 字。
- 检查正文是否有小标题、段落长度、图片数量、外链、敏感词。
- 检查是否声明原创/AI/转载/广告。
- 写文件必须加 `--confirm`；只看计划用 `--dry-run`。

## 不做什么

- 不提供视频号助手的未验证浏览器脚本；公众号编辑器的排版 DOM 已于 2026-12-14 实测，可按 `references/12-mp-editor-layout.md` 做样式注入与字段填写。登录、扫码、封面弹窗与最终发表仍由 Owner 完成。
- 不代填登录信息、不扫码、不接管账号。
- 不点最终发布/群发。
- 不自动投内容加热、直播投流、互选、带货。
- 不自动抓取他人数据；数据只来自公开只读接口或 Owner 导出。

## 半自动流程

### 视频号

1. 工具生成本地包。
2. 人工上传到视频号助手。
3. 人工填标题/描述/话题/封面/合集。
4. 人工勾选声明。
5. Owner 点发布。
6. 回填回执。

### 公众号

1. 工具检查文章并生成计划。
2. 按 `references/12-mp-editor-layout.md` 在公众号编辑器排版。
3. 人工设标题/摘要/封面/声明。
4. 手机扫码预览；不点「一键排版」。
5. Owner 在发表确认弹窗点最后「发表」。
6. 回填回执。

## 故障处理

| 现象 | 处理 |
|---|---|
| 找不到 ffmpeg | 安装 ffmpeg/ffprobe，或让 Owner 处理环境 |
| 横转竖失败 | 检查源文件编码、路径、磁盘空间；看 ffmpeg 报错 |
| 封面尺寸不对 | 重新抽帧/裁切；不要手改计划里的尺寸 |
| publish-plan.json 已存在 | 换 package，或人工处理旧计划 |
| 文章检查误报敏感词 | 人工复核上下文；不确定就问 Owner |
| 公众号预览错位 | 减少复杂排版，用不同手机再预览 |
| 预览提示「排版可优化」 | 不点「一键排版」，按手工基线复核 |
| AI 声明刷新后丢失 | 重新声明，点预览保存后再刷新 |
| 发布后数据为空 | 平台延迟；以 24h 数据为准，不编造 |

## 文件与目录

```
content-studio/weixin/<item>/
  video/                 # 视频脚本、分镜、原始素材
  article/               # 图文提纲、正文、配图
  assets/                # 标题、描述、封面、角标
  export/                # 成片
  publish-plan.json      # 视频号计划
  article-plan.json      # 公众号计划
  receipt.json           # 发布回执
```

工具只读写这个工作区，不碰其他目录。
