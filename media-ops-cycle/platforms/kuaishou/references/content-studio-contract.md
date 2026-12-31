# 快手内容工作区契约

| 字段 | 取值 |
|---|---|
| `platform` | `kuaishou` |
| `id` | `kuaishou-YYYYMMDD-slug` |
| `stage` | 十一阶段之一 |
| `status` | 共享状态机取值 |
| `publish.photo_id` | 平台返回的作品 ID，可为空 |
| `publish.receipt_status` | `submitted` / `confirmed` / `failed` |

工作区文件不得保存真实 Token、Cookie、后台截图路径或未脱敏数据。发布回执以 `photo_id` 与作品列表回读为准；审核中或未回读确认时只标记 `submitted`。
