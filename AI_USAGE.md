# AI 使用记录

## 记录 001：理解课程项目与制定 E2 工作计划

- 日期：2026-09-20
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：阅读 E2、E3 课件及四篇实验论文，梳理 A06 的工作边界和 E2 交付物。
- AI 建议摘要：将四项服务统一建模为异步 Job；FULL_CHECK 固定仓库提交和构建配置；INCREMENTAL_CHECK 强制携带历史实际依赖图、基线提交和配置；系统失败与 MD/RD 发现分开表达。
- 人工判断：采纳异步 Job、完整提交 SHA、`configuration_id`、产物引用和失败/发现分离；不把论文评价数据直接作为本组实验结果。
- 验证方式：逐页对照 E2/E3 PPT；核对 BuildChecker 和 EChecker 论文的输入、核心步骤与输出；将未与 B06 确认的内容标为提案。
- 关联产物：`README.md`、`TEAM_TASKS.md`、`BACKLOG.md`。

## 记录 002：设计真实多人 Git 协作方式

- 日期：2026-09-20
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：确保三名成员都有独立、真实且可验收的 Git 贡献。
- AI 建议摘要：按公共契约、FULL_CHECK、INCREMENTAL_CHECK 拆分文件所有权；使用三条功能分支和合并请求；每人至少形成文档、Schema、样例三类提交。
- 人工判断：采纳；禁止代签和无实质提交；最终由蔡利扬集成。
- 验证方式：检查 `TEAM_TASKS.md` 中三个任务包不存在主要文件重叠，并在 `CONTRIBUTIONS.md` 记录提交和校验结果。
- 关联产物：`TEAM_TASKS.md`、`CONTRIBUTIONS.md`。

## 后续记录模板

每次使用 AI 产生或修改设计时补充：日期、使用者、任务、提示摘要、AI 建议、采纳/修改/拒绝理由、人工验证方式、关联提交 SHA。

## 记录 003：公共异步 Job 与 Artifact 契约

- 日期：2026-09-20
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：定义四类服务共享的状态、仓库版本、构建配置、产物、finding 和系统错误结构。
- AI 建议摘要：完整 SHA 使用严格正则；`configuration_id` 作为图可比较性的必要条件；终态通过 Schema 约束 `SUCCEEDED` 有输出，`FAILED`/`TIMED_OUT` 有系统错误；所有大文件使用可追溯 Artifact 引用。
- 人工判断：采纳；Artifact 下载协议仍需 B06 确认，因此只约定 `artifact://` 语义和必要元数据，不虚构具体服务地址。
- 验证方式：使用 Python 解析 JSON，遍历检查本地 `$ref`、正则表达式和四种任务枚举；运行 `git diff --check`。
- 关联产物：`contracts/schemas/common.schema.json`、`docs/e2/INTERFACE_CONTRACT.md`、`docs/e2/adr/0001-asynchronous-job-and-artifact-reference.md`。

## 记录 004：BuildChecker FULL_CHECK 接口契约与样例

- 日期：2026-09-21。
- 使用者：王胜晟（当前操作者确认其 Git 身份为 `duomaameng <duomaameng@qq.com>`）。
- 工具：OpenAI Codex；按 Superpowers 的设计、计划、测试先行和独立代码复核流程工作。
- 提示摘要：在独立 Git 分支完成 A06 的 E2 BuildChecker 部分；设计和实施计划使用中文；定义可检查的请求、Job、图与错误报告样例，并说明 DRAFT 到 BuildChecker 的交接。
- AI 建议摘要：`FULL_CHECK` 请求固定完整提交 SHA、镜像、构建配置和 clean/build 命令；成功 Job 引用实际图、声明图和错误报告；MD/RD 放在成功分析的报告中，执行失败放在系统 `error` 中；通过本地 JSON Schema 校验和跨文件检查验证样例。
- 人工采纳与修改：设计经当前操作者确认；使用实际 Git 分支 `feat/full-check-contract`；流程文档改为中文。B06 尚未确认的镜像、命令和产物读取规则只写成提案，没有写成双方已达成的决定。
- 验证方式与结果：Codex 检查源码、Schema 与样例之间的字段关系；运行 `& .\.venv\Scripts\python.exe contracts/examples/full-check/validate_examples.py`，最终 16 项通过；运行 `git diff --check cf0fe7d..HEAD` 通过。独立复核发现 `TIMED_OUT` 曾错误接受 `EXEC_4001`，回归检查先复现失败，再补充约束使其通过。样例中的图和发现为接口演示，不是真实项目检测结果。
- 关联提交：`a2f9edc`、`64168a4`、`3c27647`、`ff56830`、`7062477`；关联文件：`contracts/schemas/full-check.schema.json`、`contracts/schemas/error-report.schema.json`、`contracts/examples/full-check/`、`docs/BUILDCHECKER_CONTRACT.md`、`docs/DRAFT_TO_BUILDCHECKER.md`。

## 记录 005：精简流程文件与填写 E2 状态

- 日期：2026-09-21。
- 使用者：王胜晟（Git 身份映射由当前操作者确认）。
- 工具：OpenAI Codex。
- 提示摘要：检查目录中作业未要求的文件；将流程文件加入 `.gitignore`；根据实际工作填写贡献、Backlog 和 AI 使用记录。
- AI 建议摘要：保留支持契约验收的样例与校验脚本；忽略本地 `.superpowers/` 和已提交的 `docs/superpowers/` 流程文档；按 Git 日志记录真实作者和提交；只把本分支已完成的 E2-04、E2-06 标为 `DONE`。
- 人工采纳与修改：当前操作者要求忽略流程文件，并确认 `duomaameng` 对应王胜晟；没有将未创建的 PR、未联系的 B06 或其他成员任务写成已完成。
- 验证方式：`git check-ignore -v` 确认忽略规则；`git log` 核对提交 SHA 与作者；专项样例校验和差异检查的结果记录于 `CONTRIBUTIONS.md`。本次文档填写仅记录可核对的状态。
- 关联既有提交：`2b753d0`（忽略规则）；本次更新文件：`CONTRIBUTIONS.md`、`BACKLOG.md`、`AI_USAGE.md`。
