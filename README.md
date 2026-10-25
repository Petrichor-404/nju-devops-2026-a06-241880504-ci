# NJU DevOps 2026 · A06

A06 课程项目仓库，持续保存 E2 及后续实验的接口契约、测试基线、服务实现和验证证据。

## 项目目标

本项目围绕 GNU Make 项目的构建依赖展开：

- **BuildChecker**：通过 clean build 的实际执行依赖与 GNU Make 声明依赖对照，检测缺失依赖（MD）和冗余依赖（RD）。
- **EChecker**：以上一提交的实际依赖图为基线，结合增量构建、源码 include 变化和 Makefile 命令变化更新依赖图并检测错误变化。
- 与配对组 B06 的 **DRAFT** 和 **MDFixer** 通过版本化接口契约交换环境、错误报告、补丁和验证结果。

最终协作链路：

```text
DRAFT → BuildChecker → EChecker → MDFixer → 重新构建、测试和检测
```

## 团队

| 成员 | 主要职责 |
|---|---|
| 蔡利扬 | 公共 Job 模型、OpenAPI、校验脚本、最终集成 |
| 王胜晟 | BuildChecker、FULL_CHECK、MD/RD 报告、DRAFT 交接 |
| 王自宽 | EChecker、INCREMENTAL_CHECK、基线与变化报告、MDFixer 交接 |

具体文件边界、分支和验收标准见 [`TEAM_TASKS.md`](TEAM_TASKS.md)。

## 仓库结构

```text
contracts/              接口 Schema、OpenAPI 和有效/无效样例
docs/e2/                E2 设计文档、ADR、配对组交接记录
docs/e3/                E3 测试基线文档
experiments/e3/         可复现实验样本和脚本
services/buildchecker/  BuildChecker 服务与 E4 镜像
services/echecker/      后续 EChecker 实现
scripts/                契约及项目级校验脚本
evidence/               可提交的验证证据；本地临时证据不入库
```

## E5：原始复现

在小组云服务器的仓库根目录运行：

```bash
bash experiments/e5/reproduce.sh work/e5-01 e4-buildchecker:241880099
```

每次使用新的结果目录。操作计划见 [E5 计划](docs/e5/PLAN.md)，运行结果与原始记录见 [E5 复现报告](docs/e5/REPRODUCTION.md)。

E5 已完成服务器构建跟踪和七项集中验收，人工对照得到 MD `main.o → config.h`、RD `main.o → unused.h`。下一项为 E6 自动检测与修复复检。

## Git 协作

E4 BuildChecker 使用 `E4实验包/A-buildchecker` 正式模板。在小组服务器的个人克隆中设置学号 Git 身份后执行 `make all`；操作步骤和进度见 [`docs/e4/BUILDCHECKER_ENVIRONMENT.md`](docs/e4/BUILDCHECKER_ENVIRONMENT.md)。

- `main` 只接收经过检查的内容。
- 王胜晟使用 `feat/full-check-contract`。
- 王自宽使用 `feat/incremental-contract`。
- 蔡利扬使用 `feat/common-contract`，并负责合并。
- 每次合并前运行 `python scripts/validate.py`；需要同时检查 B06 固定标签和公开产物时运行 `python scripts/validate.py --online`。
- 校验环境要求 Python 3.9 或更新版本；首次运行先执行 `python -m pip install -r requirements-dev.txt`。

## 配对组状态

配对组为 B06。双方已接受 `e2-contract-v1` 作为 REPAIR 联调基线，并接受 `e2-draft-contract-v3` 作为 DRAFT → BuildChecker 联调基线；固定提交、资源地址和 A06 独立验证结果分别见 `contracts/baselines/b06-repair-e2-contract-v1.json` 与 `contracts/baselines/b06-draft-e2-contract-v3.json`。
