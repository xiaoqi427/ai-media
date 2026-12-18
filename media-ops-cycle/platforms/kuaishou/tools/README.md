# 快手工具

## kuaishou_api.py

服务端快手开放平台适配器，提供 OAuth2 授权链接、授权码换令牌、自动刷新、公开信息、作品列表、视频与图片上传发布能力。图片支持 JPG / JPEG / PNG / WebP，并按文件类型设置 multipart MIME。使用前在服务端注入 `KUAISHOU_APP_ID` 与 `KUAISHOU_APP_SECRET`，生产环境注入数据库或密钥管理 Token Store。

离线验证：

```bash
python3 ../scripts/test_kuaishou_api.py
```

工具不打印凭据，不把令牌返回给客户端；发布动作仍由 Owner 人工确认。
