# NJU DevOps 2026 · A06

## 项目简介

A06 课程项目围绕 GNU Make 的构建依赖检测，维护 BuildChecker 全量检测、EChecker 增量检查契约，以及与 B06 DRAFT/MDFixer 的协作接口。

| 成员 | 主要职责 |
|---|---|
| 蔡利扬 | 公共 Job 模型、OpenAPI、校验入口与集成 |
| 王胜晟 | BuildChecker、FULL_CHECK、MD/RD 报告 |
| 王自宽 | EChecker、INCREMENTAL_CHECK、基线与变化报告 |

## 核心功能

- `full-check`：执行 clean build，对照实际文件依赖与 Make 声明，输出 MD/RD、两张图、进程记录与原始日志。
- `version`、`smoke`：查看服务版本，确认 Make、GCC、strace 构建环境。
- 独立修复副本：保留原始样例，仅修改副本 Makefile，复检并对照输入哈希。
- 版本化契约：统一异步 Job、FULL_CHECK、INCREMENTAL_CHECK 与 B06 交接样例。

## 快速启动

在 Linux 云服务器的仓库根目录执行，环境要求 Docker、Git、Python 3：

```bash
docker build \
    -f services/buildchecker/Dockerfile \
    -t e6-buildchecker:241880099 .
python3 scripts/run_e6.py --out work/e6-before
```

原始样例返回两条依赖错误，退出码为 `1`、检测状态为 `SUCCEEDED`。随后检测修复副本：

```bash
python3 scripts/run_e6.py --fixed --out work/e6-after
python3 scripts/verify_e6_evidence.py \
    --before work/e6-before/evidence/findings.json \
    --after work/e6-after/evidence/findings.json
```

预期修复后退出码为 `0`，校验输出 `passed=true`。每次重跑更换结果目录。

## 文档导航

| 内容 | 文档 |
|---|---|
| 任务与成员记录 | [BACKLOG](BACKLOG.md)、[CONTRIBUTIONS](CONTRIBUTIONS.md)、[TEAM_TASKS](TEAM_TASKS.md) |
| E2 契约与交接 | [BuildChecker](docs/e2/BUILDCHECKER_CONTRACT.md)、[EChecker](docs/e2/ECHECKER_CONTRACT.md)、[DRAFT 交接](docs/e2/DRAFT_TO_BUILDCHECKER.md) |
| E3 样例 | [MD/RD 基线](docs/e3/MD_RD_BASELINE.md) |
| E4 环境 | [运行与服务器记录](docs/e4/BUILDCHECKER_ENVIRONMENT.md) |
| E5 原始复现 | [计划](docs/e5/PLAN.md)、[报告](docs/e5/REPRODUCTION.md)、[测试审查](docs/e5/REVIEW.md) |
| E06 自动检测 | [计划](docs/e6/PLAN.md)、[设计](docs/e6/DESIGN.md)、[运行](docs/e6/RUN.md)、[实施报告](docs/e6/IMPLEMENTATION.md) |
| E7 测试与 CI | [计划](docs/e7/PLAN.md)、[运行](docs/e7/RUN.md)、[实施报告](docs/e7/IMPLEMENTATION.md)、[Gitee 接入](docs/e7/GITEE.md) |
| AI 使用记录 | [AI_USAGE](AI_USAGE.md) |

## 当前版本状态

BuildChecker 教学版 `0.2.0` 已完成 E06 实现及提交前审查：16 项服务测试通过，修复前精确两条发现、修复后为空，输入仅 Makefile 变化；make -C 子目录构建使用统一路径基准。

E7 服务器及 Gitee 云端已完成正常、故意失败与恢复验证，服务测试 17 项、独立判定测试 7 项通过。main 强制要求 e7-a-quality-gate 成功，实验 PR 已验证失败拦截和恢复通过；下一项是人工确认与合并。

教学范围：单个 Make 进程、每个 recipe 一个最终输出、项目内文件，实际依赖按成功只读打开文件建模。

E4 另一名组员重跑对照待完成。E2 配对基线采用 B06 `e2-contract-v1` 与 `e2-draft-contract-v3`，具体版本见 `contracts/baselines/`。

## E11–E12 王自宽个人集成

王自宽（241880504）在 `student/241880504/e11-e12` 接通 BuildChecker 动态基线、EChecker 增量/全量对照和当前提交 MD-only 交接，保留原 E8–E10。服务器实测 23 项 E11 测试、20 项原回归、6 条端到端链路、8 项错误消费场景全部通过；通过 SSH 转发完成真实 API 提交/轮询/下载及重启恢复验证，修复后 MD 为零。

个人报告、接口契约、真实数据清单及来源记录见 [docs/students/241880504/e11-e12](docs/students/241880504/e11-e12/个人报告.md)，接口决策见 [ADR](docs/adr/0001-e11e12-current-missing-handoff.md)。完整提交材料位于工作区 `submission/e11-e12`。本组实际仓库接入采用有完整提交历史的小型教学 C/Make 子项目；B06 双方签收及平台 CI 未执行。用户明确授权后，个人分支已推送到 Gitee；API 返回 401，浏览器工具因无法可靠确认当前 URL 而停止，PR 尚未创建，正文已准备。未将服务器运行写成平台流水线。
