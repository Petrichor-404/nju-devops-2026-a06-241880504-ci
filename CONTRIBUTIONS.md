# 个人贡献记录

本文件只记录 Git 中可核对的已提交工作，不把工作记到其他 Git 作者名下。`duomaameng <duomaameng@qq.com>` 对应王胜晟；下表同时保留实际 Git 作者以便核对。

## 提交记录

| 成员（Git 作者） | 分支 | 提交 SHA | 工作内容 | 关联文件 | 验证结果 |
|---|---|---|---|---|---|
| 蔡利扬（`蔡利扬 <Kurisu188@outlook.com>`） | 基础提交 | `0569ad4945ba87be61ccddd4ffeaf3e06a428659` | 建立仓库结构与团队分工 | `README.md`、`TEAM_TASKS.md`、`BACKLOG.md`、`AI_USAGE.md` 等 | 本次核对提交存在；未重跑当时的验证。 |
| 蔡利扬（同上） | `feat/common-contract` 基础 | `cf0fe7d7374bd00974794396c11a9972303d3b03` | 定义公共异步 Job、Artifact 和接口说明 | `contracts/schemas/common.schema.json`、`docs/e2/` | 本次核对提交存在；未重跑当时的验证。 |
| 蔡利扬（同上） | `feat/common-contract` | `f104b5bc7f4044a119d1b46aab5d64e70cf89de8` | 创建可复现的缺失依赖交接样本 | fixture、`verify.sh`、验证日志 | Ubuntu 22.04、GNU Make 4.3、GCC 11.4.0；增量输出 1、clean 输出 2。 |
| 蔡利扬（同上） | 同上 | `73c6a6f0a0f8c70c0e44d7fef5529514f8ff3eb4` | 发布 A06 → B06 MISSING 报告 v1 | `missing-report.json`、交接 README | JSON 结构和跨字段检查通过。 |
| 蔡利扬（同上） | 同上 | `34683cbf8ef126d2ce299aac4137b5613564e86c` | 按实际 Gitee Raw 响应修正读取契约并发布 v2 | `missing-report.json`、交接 README | HTTPS 200；正文可解析 JSON；公开证据含 PASS。 |
| 蔡利扬（同上） | 同上 | `0375381397d0998e0a6999bee02991aa91de10e6` | 独立评审并接受 B06 REPAIR 契约基线 | common Schema、固定基线清单、ADR-0002、联网验证脚本 | B06 校验 21/21；A06 校验 22/22；补丁应用和增量行为通过。 |
| 王胜晟（`duomaameng <duomaameng@qq.com>`） | `feat/full-check-contract` | `06496d5de55ef5e56ae7ce2c113854d8590db9f9` | 建立 BuildChecker 设计记录 | `docs/superpowers/specs/` | 流程文档；后续停止 Git 跟踪，不作为最终作业文件。 |
| 王胜晟（同上） | 同上 | `7e79ace676f08b35c160bad9ed46f0c329ea896e` | 将设计记录译成中文 | `docs/superpowers/specs/` | 同上。 |
| 王胜晟（同上） | 同上 | `a85208a2c543ce6204f0ed5b2dfd9ef04e9ab9f6` | 建立分步实施计划 | `docs/superpowers/plans/` | 同上。 |
| 王胜晟（同上） | 同上 | `3414b16a040a1fad89bc192aa7090658a712daa9` | 调整计划标题以供流程脚本读取 | `docs/superpowers/plans/` | 同上。 |
| 王胜晟（同上） | 同上 | `a2f9edc6c43d9ea10a7031c23d9c49dc269a3263` | 定义 FULL_CHECK 请求、输入约束和有效/无效样例 | `contracts/schemas/full-check.schema.json`、`contracts/examples/full-check/` | 最终分支样例校验覆盖此契约，见下文。 |
| 王胜晟（同上） | 同上 | `64168a4b86a09e8956d18e9eb53514158ce15861` | 增加 Job、图产物引用及成功/失败样例 | 同上 | 同上。 |
| 王胜晟（同上） | 同上 | `3c27647db94d27fb5d7dd762d7f786a856b6a56f` | 定义 MD/RD 错误报告和跨文件一致性检查 | `contracts/schemas/error-report.schema.json`、`contracts/examples/full-check/` | 同上。 |
| 王胜晟（同上） | 同上 | `ff56830d3589e789929a0694d98ee3cb18849b4a` | 说明 BuildChecker 契约和 DRAFT 交接提案 | `docs/e2/BUILDCHECKER_CONTRACT.md`、`docs/e2/DRAFT_TO_BUILDCHECKER.md` | 对照 Schema 与样例；B06 尚未确认提案。 |
| 王胜晟（同上） | 同上 | `70624772ae3aaf584b6452a206c378c1275df2b8` | 约束 TIMED_OUT 必须使用 `EXEC_4002` | FULL_CHECK Schema、校验器、说明 | 回归检查先失败后通过；最终校验覆盖此约束。 |
| 王胜晟（同上） | 同上 | `2b753d0d16eb156bf2b153c8458f5242c2ecc28b` | 忽略本地流程文件并停止跟踪两份流程文档 | `.gitignore`、`docs/superpowers/` | `git check-ignore` 确认规则生效，本地文件保留。 |

最终分支验证：在 `505968f` 执行 `python contracts/examples/full-check/validate_examples.py`，16 项样例及一致性检查通过；`git diff --check cf0fe7d..505968f` 通过。这是契约样例验证，不是实际 BuildChecker 检测实验。

## 合并请求记录

| 合并请求 | 作者 | 审核者 | 校验命令与结果 | 合并提交 |
|---|---|---|---|---|
| 尚未创建 | — | — | — | — |

## 填写规则

1. 使用 `git rev-parse HEAD` 获取完整提交 SHA。
2. “工作内容”描述设计或实现结果，不写“完成任务”等空泛文字。
3. “验证结果”必须包含实际执行的命令和结果摘要。
4. 团队讨论形成的共同决定写入 ADR；各自实现仍按提交作者记录。
5. 本文件自身的更新提交无法在同一次提交中写入自己的最终 SHA；使用 `git log --format="%H %an <%ae> %s" -- CONTRIBUTIONS.md` 核对。
