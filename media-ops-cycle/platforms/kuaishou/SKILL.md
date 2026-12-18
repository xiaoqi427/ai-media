---
name: kuaishou-ops-cycle
description: 快手专业运营 Cycle（kuaishou-ops-cycle）。触发：快手运营、快手短视频、快手授权、快手发布、快手作品数据、快手合规。输出：十一阶段运营闭环 + 快手开放平台服务端适配器。
metadata:
  author: xiaoqi427
status: draft
layer: "01-value-loops"
---

# 快手专业运营 Cycle（kuaishou-ops-cycle）

快手模块沿用 `../../core/workflow.md` 的统一状态、角色、门禁与交接约定，内容形态默认为竖屏短视频（9:16），可复用跨平台选题、包装、发布门槛与复盘方法。与平台直接相关的授权、上传、发布、公开信息和作品列表能力由 `tools/kuaishou_api.py` 提供服务端适配。

## 阶段

`positioning → trend-scan → topic → script → packaging → produce → qa → compliance → publish-gate → publish → retro`

每个工作项一个目录：`content-studio/kuaishou/<item>/`，至少包含 `item.json`、`script.md`、`checklist.md`、`publish.json`；有封面与成片时放 `assets/` 与 `export/`。不要把真实账号、Token 或作品后台数据写入这些文件。

## 快手开放平台能力

- 授权：生成 OAuth2 授权链接，用回调 `code` 换取 `access_token`、`refresh_token`、`open_id`，并通过服务端 Token Store 记录授权状态。
- 刷新：访问受保护接口前检查过期时间，必要时自动用 `refresh_token` 换新令牌并回写 Token Store。
- 发布：视频与图片都完成 `start_upload → multipart upload → publish`，返回 `photo_id`；图片支持 JPG / JPEG / PNG / WebP，并按文件类型设置 multipart MIME；发布动作仍必须过 Owner 人工门禁。
- 数据：读取昵称、头像等公开信息，以及作品列表的 `photo_id`、标题、封面、播放地址、创建时间和互动计数。
- 稳定性：错误码 10000306 使用 0.5s / 1s / 2s 指数退避；连续 3 次失败后熔断 60 秒。

接口契约、环境变量和安全边界见 `references/api-contract.md`；工具入口见 `tools/README.md`。

## 发布前硬门槛

沿用共享 P0：单点选题、前 3 秒给结果、手机可读封面标题、一手证据、只发一次、AI 声明、Owner 授权与回执字段。快手模块可加严，不可放宽。

## 工具与自检

- `tools/kuaishou_api.py`：标准库实现的服务端客户端，不保存客户端凭据、不输出敏感值。
- `scripts/test_kuaishou_api.py`：离线行为测试，覆盖授权、刷新、读取、发布、退避、熔断与敏感信息拦截。
- `scripts/selftest.py`：结构检查并运行上述行为测试。

任何发布、删除或评论动作都需要 Owner 明确授权；`publish` 门禁固定为 `manual` 且负责人是 `human:owner`。
