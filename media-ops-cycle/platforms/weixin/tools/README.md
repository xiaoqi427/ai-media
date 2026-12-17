# 微信模块工具

本模块内置自闭环工具集，核心使用 `weixin-prep.py`：

```bash
python3 tools/weixin-prep.py video --help
python3 tools/weixin-prep.py article --help
```

## 分工

| 命令 | 作用 | 产物 |
|---|---|---|
| `video` | 横转竖、抽帧、三版封面、短标题/描述规范化 | `export/<日期>-vertical.mp4`、`assets/cover-*.jpg`、`publish-plan.json` |
| `sph-vertical.py`（`tools/`） | 16:9→9:16 深色排版框竖屏：`--safe-margin 96 --text-max-width 840`（v3 默认，前景 888×500@96,710，文字 x 120–960），`--bg` 复用排版底图 | `export/<日期>-vertical.mp4`、`export/<日期>-vertical-bg.png` |
| `article` | 标题、摘要、正文、封面、声明、敏感词检查 | `article-plan.json` |

## 规则

- 每次执行都要先看 `--help` 与 `--dry-run`，确认输入输出。
- 写文件必须加 `--confirm`；不加只校验或打印计划。
- 工具只读本地文件，不上传、不登录、不读写 Cookie/Token。
- 不点最终发布；发布由 Owner 在视频号助手或公众平台完成。
- 可复用的新脚本沉淀到本目录 `tools/`，并补自检。

## 边界

- 不投内容加热、不投直播、不接互选、不带货、不买公众号广告。
- 不下载第三方素材，不绕过平台审核。
- 不伪造播放、点赞、评论、粉丝、阅读、成交数据。
