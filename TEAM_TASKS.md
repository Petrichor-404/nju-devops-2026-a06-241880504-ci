# A06 E2 团队分工与 Git 计划

> 团队：A06。成员为蔡利扬、王胜晟、王自宽；学号待补充。

## 协作原则

- 每位成员使用自己的 Git 账号、姓名和邮箱提交，禁止代签或改写他人作者信息。
- 每位成员在独立分支工作，通过合并请求或由成员 1 审核后合并。
- 一次提交只完成一个可说明、可验证的事项；提交信息写清产物和验证结果。
- 在 `CONTRIBUTIONS.md` 中记录每个提交 SHA、作者、产物和验证命令。
- 不使用“改空格”“改名字”等无实质内容的提交凑贡献记录。

## 蔡利扬：公共契约与集成负责人

分支：`feat/common-contract`

负责文件：

- `contracts/schemas/common.schema.json`
- `contracts/openapi.yaml`
- `scripts/validate.py`
- `README.md`
- `BACKLOG.md`
- `AI_USAGE.md`
- `CONTRIBUTIONS.md`
- B06 反馈合并和最终一致性检查

建议提交：

1. `chore: initialize A06 E2 contract workspace`
2. `feat: define common async job lifecycle and error model`
3. `feat: add OpenAPI endpoints and contract validator`
4. `docs: integrate B06 decisions and finalize E2 evidence`

验收标准：四类任务能使用统一 Job 模型表达；状态、系统错误、产物引用含义一致；全部有效和无效样例通过校验。

## 王胜晟：BuildChecker 与全量检测负责人

分支：`feat/full-check-contract`

负责文件：

- `contracts/schemas/full-check.schema.json`
- `contracts/schemas/error-report.schema.json`
- `contracts/examples/full-check/`
- `docs/e2/BUILDCHECKER_CONTRACT.md`
- `docs/e2/DRAFT_TO_BUILDCHECKER.md`

任务：

1. 从 BuildChecker 论文和 E2 PPT 提炼 FULL_CHECK 输入、输出与证据字段。
2. 定义仓库完整 SHA、构建环境、`configuration_id`、clean build 命令。
3. 定义实际依赖图、声明依赖图、MD/RD 报告和证据结构。
4. 给出至少一个有效请求、一个成功响应、一个无效请求。
5. 写清 B06 的 DRAFT 输出如何作为 BuildChecker 的环境输入。

建议提交：

1. `docs: specify BuildChecker full-check contract`
2. `feat: add full-check and error-report schemas`
3. `test: add full-check valid and rejected examples`

验收标准：能够回答“固定哪个提交、在哪个环境执行什么 clean build、返回哪些图和 MD/RD 证据”。

## 王自宽：EChecker 与增量检测负责人

分支：`feat/incremental-contract`

负责文件：

- `contracts/schemas/incremental-check.schema.json`
- `contracts/schemas/delta-report.schema.json`
- `contracts/examples/incremental-check/`
- `docs/ECHECKER_CONTRACT.md`
- `docs/ECHECKER_TO_MDFIXER.md`
- `docs/adr/0002-baseline-compatibility.md`

任务：

1. 从 EChecker 论文和 E2 PPT 提炼 INCREMENTAL_CHECK 输入、输出与证据字段。
2. 定义 `base_commit`、当前提交、历史实际图和 `configuration_id`。
3. 明确基线提交或构建配置不匹配时必须拒绝，而不是继续分析。
4. 定义新增、消除、保持不变的 MD/RD 变化报告。
5. 给出至少一个有效请求和两个无效基线请求。
6. 写清传给 B06 MDFixer 的内容只能包含当前提交上的 MISSING 发现。

建议提交：

1. `docs: specify EChecker incremental contract`
2. `feat: add baseline and delta report schemas`
3. `test: add incremental and baseline rejection examples`

验收标准：能够回答“基线来自哪个提交和配置、怎样更新依赖图、哪些变化交给 MDFixer”。

## 推荐协作流程

```bash
git clone <远程仓库地址>
git switch -c feat/full-check-contract   # 成员 2
git switch -c feat/incremental-contract  # 成员 3

# 完成一个小任务后
git add <本次相关文件>
git commit -m "清晰的提交说明"
git push -u origin <自己的分支>
```

合并前由另一位成员按 README 执行校验，并在合并请求中记录结果。蔡利扬只负责审查和集成，不替王胜晟、王自宽创建提交。

## 与 B06 的边界

A06 可以先提出 DRAFT 和 REPAIR 的接口草案，但最终字段需要 B06 确认。联系上 B06 后，由蔡利扬记录结论；王胜晟确认 DRAFT → BuildChecker，王自宽确认 EChecker → MDFixer。
