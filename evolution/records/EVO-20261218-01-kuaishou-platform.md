# EVO-20261218-01 · 新增快手平台模块

| 字段 | 值 |
|---|---|
| ID | EVO-20261218-01 |
| 开始日期 | 2026-12-18 |
| 最后更新 | 2026-12-18 |
| 状态 | 完成 |
| 对象 | `media-ops-cycle` 平台架构 / 快手模块 / 合规与增长内核 |
| 触发 | GitHub issue #2：新增快手平台授权、令牌刷新、发布与数据能力 |
| Owner 决策 | 沿用既有平台架构与安全红线；新增平台先接入核心接口，不放宽 Owner 发布门禁 |
| 验证结论 | 快手模块 84/0；统一自检 216/0；整库防泄漏 0 风险；evolution 自检 106/0 |

## 方案

### 背景与问题

- 原平台矩阵只覆盖 B站、抖音、小红书、微信，快手内容缺少独立模块与服务端开放平台适配。
- 快手接口需要 OAuth2 授权、令牌自动刷新、视频上传发布、公开信息与作品列表；同时必须处理限流与敏感信息外泄风险。

### 目标

- 按 `platforms/<platform>` 结构新增 `kuaishou` 平台模块。
- 提供授权链接、授权码换令牌、令牌刷新、公开信息、作品列表、上传与发布能力。
- 用可注入 Token Store 表达服务端持久化边界，用测试约束令牌记录与刷新行为。
- 对错误码 10000306 使用指数退避，并在连续失败后熔断。
- 将快手接入平台路由、平台矩阵、合规规则库、viral-lab 平台白名单与统一自检。

### 非目标 / 边界

- 不在脱敏仓库内置数据库实现；生产环境自行把 `TokenStore` 接到数据库或密钥管理系统。
- 不执行真实发布；`publish` 门禁仍为 Owner 人工确认。
- 不伪造快手专属合规规则；先复用共性规则，拿到官方规则页证据后再按协议细化。

### 改动清单

- [x] `media-ops-cycle/platforms/kuaishou/`：新增平台模块、接口契约、配置、模板、工具、行为测试与自检。
- [x] `media-ops-cycle/tools` 相关实现：新增 `kuaishou_api.py` 服务端适配器。
- [x] `media-ops-cycle/scripts/selftest.py`：快手加入平台清单与统一自检。
- [x] `media-ops-cycle/SKILL.md`、`core/workflow.md`、`core/platform-matrix.md`、`README.md`：路由与平台矩阵更新。
- [x] `media-ops-cycle/core/compliance/`：快手平台映射、合规版本记录与规则文档同步。
- [x] `media-ops-cycle/core/viral-lab/`：快手加入平台白名单、诊断与模板取值。

### 风险 / 需 Owner 确认

- 快手开放平台文档与社区参考实现存在版本差异；当前实现按 OAuth2 与 `photo/start_upload → upload → publish → photo/list` 链路组织，首次真实联调时需用沙箱或测试账号确认字段拼写。
- 生产 Token Store、数据库表结构与密钥管理策略需要部署方确认。
- 快手专属合规细规则待官方规则页证据补齐。

## 执行日志

- `2026-12-18` 先写快手适配器行为测试，首跑因实现缺失失败；随后实现标准库客户端并补齐授权、自动刷新、读取、发布、退避、熔断与错误脱敏。
- `2026-12-18` 新增快手平台模块结构与自检，首跑 84/0。
- `2026-12-18` 接入根路由、平台矩阵、合规 v1.1.0 与 viral-lab；统一自检发现原测试把快手当未知平台，修正后 216/0。
- `2026-12-18` 补齐图片发布链路与 JPG / JPEG / PNG / WebP MIME 测试，同时更新平台文档与 viral-lab 默认平台清单；三条仓库自检最终全绿。

## 验证证据

| 检查 | 命令 / 方法 | 结果 |
|---|---|---|
| 快手模块 | `python3 media-ops-cycle/platforms/kuaishou/scripts/selftest.py` | TOTAL 84 / FAIL 0 |
| 统一自检 | `python3 media-ops-cycle/scripts/selftest.py` | TOTAL 216 / FAIL 0 |
| 防泄漏 | `python3 media-ops-cycle/tools/audit_leakage.py --target ..` | 808 files / 0 risks |
| 进化台账 | `python3 evolution/selftest.py` | TOTAL 106 / FAIL 0 |

## 结果与后续

- 结果：快手成为第五个平台模块，核心开放平台能力与安全边界落地，统一自检全绿。
- 遗留 / 下一步：真实账号沙箱联调、生产 Token Store 接入、快手专属合规规则证据补齐。
- 关联文件：`media-ops-cycle/platforms/kuaishou/`、`media-ops-cycle/scripts/selftest.py`、`media-ops-cycle/core/compliance/`、`media-ops-cycle/core/viral-lab/`。
