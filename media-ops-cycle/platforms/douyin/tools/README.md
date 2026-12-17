# 抖音工具与自我进化

## 规则

- 每次执行都要沉淀：把可复用的检查、解析、素材处理脚本放进本目录，并在本文件登记。
- 默认只读；会写入或点击的脚本必须显式 `--confirm`，发布类动作永不自动执行。
- 不上传第三方，不保存账号、口令、Cookie、Token。
- 脚本只用标准库或本机已有依赖，不含网址与绝对路径。
- 新增脚本后同步补 `scripts/selftest.py` 的存在性与关键词检查。

## 现有工具

### `douyin-publish.mjs`

连接 Owner 已登录 Chrome（CDP），复用创作者中心标签页；默认只读，写入与点击必须 `--confirm`，本工具不点最终发布按钮。

- `open` / `dump`：打开上传页 / 读取页面结构，可加 `--shot` 截图。
- `upload --file <video> --confirm`：上传视频并等待编辑页。
- `fill --title-file <path> --desc-file <path> --confirm`：填标题与简介。
- `topics --desc-file <path> --topics 'a,b,c' --confirm`：用官方话题建议逐条加话题，避免只转义最后一个井号。
- `setfile --selector <css> --file <path> --confirm`：给隐藏 file input 设置封面。
- `type --text <text> --confirm` / `press --key <Enter|Space|Backspace> --confirm`：补输入与按键。

依赖 Playwright，可用 `PLAYWRIGHT_MODULE` 指定包路径。封面、作者声明与最终发布由人工在页面确认后执行。

### `douyin-vertical.py`

横屏成片转 9:16：默认走**深色排版框 v3**——先由视频号 `sph-vertical.py --safe-margin 96 --text-max-width 840` 生成 1080×1920 深色排版底图，再用本工具 `--bg bg.png --safe-margin 96` 把正片缩到 888×500 放在 x=96 / y=710（文字 x 120–960，19.5:9/20:9 手机裁切不遮字、两侧不露背景窄条）；不传 `--bg` 时仍用模糊背景；`--safe-margin 120`（840×473@120,723）仅为 v2 旧版留档。可选 1080×1920 角标；按 `--cover-at` 抽帧输出 1080×1920 与 3:4 封面，按 `--cover-4x3` 输出 4:3 横版封面。只调用本机 ffmpeg/ffprobe，不上传文件。

```
python3 tools/douyin-vertical.py --input input-16x9.mp4 --out output-9x16.mp4 \
  --bg bg-v3.png --safe-margin 96 --cover-at 40 --cover-4x3 cover-16x9.jpg
```

加 `--dry-run` 只打印命令；加 `--json-out` 写结果摘要。

计划沉淀：

- 公开数据体检：只读账号与作品公开信息。
- 封面安全区检查：检查竖版封面关键信息是否落在信息流安全区。
- 脚本转字幕：逐字稿转 SRT，按时间轴切分。

## 命名

浏览器自动化用 `douyin-<动作>.mjs`，只读检查用 `douyin_<动作>.py`；参数用长选项，输出支持 `--json-out` 或 JSON。
