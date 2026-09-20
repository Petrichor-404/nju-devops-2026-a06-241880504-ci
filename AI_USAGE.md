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
