# @author xiaoqi427
# .media-ops-cycle 运行时与个性化配置目录

本目录是 `media-ops-cycle` 的运行时工作区与个性化配置目录。

## 目录结构

- `config.yaml`: 本地个性化与品牌配置（由 `config.example.yaml` 复制后修改，禁止提交）。
- `config.example.yaml`: 默认配置模板（已入库）。
- `credentials/`: 本地账号会话、授权 Token、Cookie 隔离目录（严禁入库）。
- `sessions/`: 运行时会话状态与中间结果暂存。
- `logs/`: 本地执行日志与自检报告。

## 安全与防泄漏原则

1. 严禁把明文密码、API Token、平台 Cookie 提交至 Git 仓库。
2. 所有涉及平台的发布、投流均需 Owner 手工确认门禁。
3. 执行发布准备前，需运行 `tools/audit_leakage.py` 确保无敏感信息外泄。
