# Gitee 流水线接入

## 环境要求

实验使用现有仓库 `yuisawe/nju-devops-2026-a06`。平台配置需要 Gitee 登录、仓库流水线权限和分支管理权限；流水线执行环境应满足 [门禁运行指南](RUN.md) 的 Docker 与 SYS_PTRACE 要求。

## 最短操作步骤

1. 在仓库的“流水线”入口开通或编辑流水线，选择本轮实验分支。
2. 配置 Linux 执行环境，在仓库根目录执行 `bash ci/run_e7.sh work/e7-ci`。
3. 归档 work/e7-ci.tar.gz，并保留门禁日志与运行链接。
4. 确认平台提供的合并检查规则，将本轮门禁成功设为合并条件，并保存实际配置。
5. 在实验 PR 中设置 FAIL_DEMO=true 运行，保存检查失败及实际合并拒绝结果。
6. 恢复正常判定，确认最新提交的检查通过后完成实验合并，保存最终记录。

## 成功标志

正常流水线通过；错误判定导致流水线失败并被合并规则拦截；恢复后最新提交检查通过并合并。

## 常见故障

| 表现 | 处理 |
|---|---|
| 流水线开通入口受限 | 核对手机号绑定、仓库状态和开通权限 |
| 保护分支只限制成员 | 继续配置检查结果与合并条件的关联，使用失败 PR 实测 |
| 执行环境缺少 Docker 或 ptrace 能力 | 配置具备相应能力的 Linux 执行环境 |

## 平台说明

Gitee 官方说明提供了 [流水线开通条件](https://help.gitee.com/enterprise/pipeline/questions/can-not-open-pipeline)和 [保护分支规则](https://help.gitee.com/enterprise/repo/%E8%AE%BE%E7%BD%AE%E4%BF%9D%E6%8A%A4%E5%88%86%E6%94%AF)。保护分支的成员权限与按检查结果拦截合并分别配置，验收以失败检查下的实际拒绝结果为准。

课程 GitHub workflow 和保护规则保留在 ci/reference/，用于对照课程要求。Gitee 流水线配置保存于 `.workflow/e7-a-quality-gate.yml`，触发范围为 E7 实验分支。

当前自定义构建环境采用 native 模式执行相同门禁。首次运行记录显示该环境提供 Python、具备仓库克隆与归档能力，Docker 命令由 native 执行器替代。
