# Gitee 流水线接入

## 环境要求

实验使用现有仓库 `yuisawe/nju-devops-2026-a06`。平台配置需要 Gitee 登录、流水线权限和分支管理权限。云端使用 Linux native 模式；本机可信控制端使用管理员短期 API 凭据回写检查状态。

## 最短操作步骤

1. 在仓库的“流水线”入口开通或编辑流水线，选择本轮实验分支。
2. 配置 Python 3.13，清除平台预装包 PYTHONPATH；创建虚拟环境并按 requirements-dev.lock 安装，补齐 gcc、make、libc6-dev、strace、git，执行 `E7_RUNTIME=native bash ci/run_e7.sh work/e7-ci`。
3. 归档 work/e7-ci.tar.gz，并保留门禁日志与运行链接。
4. 在可信本机核对构建提交、八项结果与退出码，通过 `scripts/publish_gitee_check.py` 回写固定名称 `e7-a-quality-gate`。在 main 保护规则中将该检查成功设为合并条件。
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
| 流水线完成后 PR 检查页为空 | 通过可信控制端将构建结果回写 check-runs，再绑定保护规则 |

## 平台说明

Gitee 官方说明提供了 [流水线开通条件](https://help.gitee.com/enterprise/pipeline/questions/can-not-open-pipeline)和 [保护分支规则](https://help.gitee.com/enterprise/repo/%E8%AE%BE%E7%BD%AE%E4%BF%9D%E6%8A%A4%E5%88%86%E6%94%AF)。保护分支的成员权限与按检查结果拦截合并分别配置，验收以失败检查下的实际拒绝结果为准。

课程 GitHub workflow 和保护规则保留在 ci/reference/，用于对照课程要求。Gitee 流水线配置保存于 `.workflow/e7-a-quality-gate.yml`，触发范围为 E7 实验分支。

当前自定义构建环境采用 native 模式执行相同门禁。首次运行记录显示该环境提供 Python、具备仓库克隆与归档能力，Docker 命令由 native 执行器替代。

## 可信控制端

回写脚本在本机运行，先核对 PR 最新 head SHA 与构建提交，再校验八项结果及 CI 退出码，绑定 PR 内部 ID 创建检查项并写入结论。凭据由管理员保存在忽略目录 `work/gitee-check-token.txt`，仅用于调用 Gitee API。完成实验后撤销短期令牌。

```powershell
python scripts/publish_gitee_check.py `
    --run-record evidence/e7/gitee-20261025/run-5.json `
    --pull 1 `
    --token-file work/gitee-check-token.txt `
    --out work/e7-gitee-failed-check.json
```

加 `--dry-run` 可检查请求内容。回写程序由可信本机执行，管理员凭据与 PR 构建环境隔离；检查记录链接到真实 Gitee 构建页面。

令牌配置采用仓库级短期令牌，范围选择当前仓库，授权 projects、pull_requests 及平台强制的 user_info。保护规则要求新提交重新上传检查状态；每次构建完成后，由控制端核对并执行回写命令。

当前运行与下一项见 [实施报告](IMPLEMENTATION.md)。接口参考：[Gitee Open API](https://gitee.com/api/v5/swagger)、[Checks SDK](https://github.com/gitee-php/gitee-sdk)。
