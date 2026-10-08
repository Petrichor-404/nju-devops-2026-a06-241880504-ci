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
services/build-checker/ 后续 BuildChecker 实现
services/echecker/      后续 EChecker 实现
scripts/                契约及项目级校验脚本
evidence/               可提交的验证证据；本地临时证据不入库
```

## 当前阶段：E2

E2 只定义可执行、可验证的接口契约，不要求部署 HTTP 服务。完成标准：

- 四类异步任务可由统一 Job 模型表达；
- FULL_CHECK 与 INCREMENTAL_CHECK 有完整请求、响应和拒绝样例；
- 系统执行失败与正常检测到 MD/RD 明确分离；
- 产物引用绑定生产任务、提交 SHA 和构建配置；
- B06 能理解并确认 DRAFT → BuildChecker 与 EChecker → MDFixer 的交接；
- 每项工作可追溯到真实成员提交。

## Git 协作

- `main` 只接收经过检查的内容。
- 王胜晟使用 `feat/full-check-contract`。
- 王自宽使用 `feat/incremental-contract`。
- 蔡利扬使用 `feat/common-contract`，并负责合并。
- 每次合并前运行 `python scripts/validate.py`；需要同时检查 B06 固定标签和公开产物时运行 `python scripts/validate.py --online`。
- 校验环境要求 Python 3.9 或更新版本；首次运行先执行 `python -m pip install -r requirements-dev.txt`。

## 配对组状态

配对组为 B06。双方已接受 `e2-contract-v1` 作为 REPAIR 联调基线，并接受 `e2-draft-contract-v3` 作为 DRAFT → BuildChecker 联调基线；固定提交、资源地址和 A06 独立验证结果分别见 `contracts/baselines/b06-repair-e2-contract-v1.json` 与 `contracts/baselines/b06-draft-e2-contract-v3.json`。


## E4 可重复工程环境

已加入课程实验包的 A-buildchecker 原版模板。E2/E3 内容继续保留。

服务器准备好 Docker、Compose、buildx 后，每名组员在自己的学号目录克隆本仓库，设置本地 Git 身份，再执行 `make doctor` 和 `make all`。详细操作、预期结果和留证据规则见 [E4 操作说明](docs/e4/README.md)。

仅在个人克隆中设置 `git config --local user.name <学号>` 和 `git config --local user.email <学号>@localhost`；运行证据保存在 `work/<时间>/`，不提交。A 组 E4 无需真实 API Key。
