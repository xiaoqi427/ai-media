# 快手开放平台接口契约

基础域名为 `open.kuaishou.com`。适配器仅允许在服务端运行，凭据通过环境变量注入，令牌通过受控 Token Store 保存；不把 `app_secret`、`access_token`、`refresh_token` 写入日志、客户端响应、浏览器本地存储或仓库文件。

## 核心接口

| 能力 | 方法与路径 | 说明 |
|---|---|---|
| 授权链接 | `GET /oauth2/authorize` | 生成 OAuth2 跳转链接，不携带 `app_secret` |
| 换取令牌 | `POST /oauth2/access_token` | `authorization_code` 换 `access_token`、`refresh_token`、`open_id` |
| 刷新令牌 | `POST /oauth2/refresh_token` | 受保护接口前检查过期并自动刷新 |
| 公开信息 | `GET /openapi/user_info` | 返回昵称、头像、城市、粉丝与关注数 |
| 作品列表 | `GET /openapi/photo/list` | 返回 `photo_id`、标题、封面、播放地址、时间与互动数 |
| 初始化上传 | `POST /openapi/photo/start_upload` | 返回 `upload_token` |
| 上传媒体 | `POST /api/upload/multipart` | 使用 `upload_token` 与 multipart 表单；图片按扩展名设置 MIME |
| 发布媒体 | `POST /openapi/photo/publish` | 返回 `video_info.photo_id`，视频与图片共用公开 `photo` 链路 |

## 服务端配置

```bash
export KUAISHOU_APP_ID="你的应用 ID"
export KUAISHOU_APP_SECRET="你的应用 Secret"
```

`KuaishouClient` 支持注入 `TokenStore`，生产实现应落到数据库或密钥管理系统，并按 `open_id` 保存不可变令牌记录。回调处理只保存脱敏后的授权状态、scope 与到期时间；日志中最多记录 `open_id` 和操作结果，不记录令牌本体。

## 稳定性与安全

- 快手限流错误码 `10000306` 触发 0.5s、1s、2s 指数退避，最多重试 3 次。
- 连续 3 次失败后熔断 60 秒，熔断期间直接拒绝请求，避免放大限流。
- API 错误只包含端点与错误码，不透出平台响应正文，避免间接泄漏敏感值。
- 上传与发布必须由服务端持有凭据；客户端只接收业务结果与 `photo_id`。
- 发布成功后先用作品列表回读核对，再向 Owner 报告，不把 HTTP 成功直接等同公开成功。
- 图片发布支持 `.jpg`、`.jpeg`、`.png`、`.webp`；不支持扩展名应在上传前拒绝，不猜测 MIME。
