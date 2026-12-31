## ELI5

<!-- 用一两句大白话说明：这个 PR 改了什么、为什么值得改。 -->

## 问题（Problem）

<!-- 必填：哪里不对、影响谁、现在是什么表现。PR 检查会验证本段非空且不是占位文字。 -->

## 改了什么（What Changed）

<!-- 说清改动范围和用户能看到的变化；保持一个 PR 只做一件事。 -->

## 为什么（Why）

<!-- 为什么这样改；相比其他做法好在哪里。 -->

## 关联 issue（Linked Issue）

<!-- 外部贡献者必须关联真实 issue，只写 Refs 不够；由 issue 流程派活时写 Closes #n。 -->
Closes #

## 视觉证明（Visual Proof）

<!-- 界面 / 行为 / 文档渲染变化必须附前后截图、录屏或对比；确实没有可视变化就保留 N/A 并写原因。 -->
N/A — 

## 测试（Testing）

<!-- 写清实际验证了什么；以下三条自检改完必跑，PR 上 CI 也会跑。 -->
- [ ] `python3 media-ops-cycle/scripts/selftest.py` → FAIL 0
- [ ] `python3 media-ops-cycle/tools/audit_leakage.py --target ..` → 0 风险
- [ ] `python3 evolution/selftest.py` → FAIL 0
- [ ] 没有引入真实品牌名 / 账号名 / 自有作品 ID / 自有后台数据 / 本机绝对路径 / 外链敏感信息

手动 / 自动化测试补充：

## 性能影响（Performance）

<!-- 必填：说明对运行时间、CI 或使用成本的影响；没有影响就写成 `None, because ...` 并写原因。PR 检查会验证本段非空且不是占位文字。 -->
None, because 

## 风险（Risk）

**Level:** Low

<!-- 可能坏什么、影响谁、如何回滚。 -->

## AI 披露（AI Disclosure）

<!-- 使用了哪个 AI 工具 / 模型；没用到写 N/A。 -->

## Review

<!-- 提交前自查：脱敏红线、跨平台 / 路径、引用完整性、安全、性能。 -->

## 自检清单（Checklist）

- [ ] PR 小而聚焦，一个话题
- [ ] 写清了改了什么、为什么（ELI5、前后变化、机制、为什么不用替代方案）
- [ ] 写清了风险与回滚方式
- [ ] 有视觉变化时附前后证明，否则 Visual Proof 写了 N/A 和原因
- [ ] 测试清单已勾选并写明实际跑过的验证
- [ ] 已自查正确性、安全、脱敏与性能
- [ ] 外部贡献者已阅读 `CONTRIBUTING.md` 的 Community PRs 说明
