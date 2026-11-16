# AI 使用记录

## E11–E12：蔡利扬 241880538，2026-11-12

Codex 辅助合并已发布成员分支、实现 API/任务生命周期改动、编写 6 项独立测试与真实头文件移除验收、执行 Docker 和 SSH API 验证、核验 B06 固定公开代码、准备 Gitee 原生门禁及报告。来源、实测 SHA、限制与在线参与状态见 docs/students/241880538/e11-e12/AI_USAGE.md 和个人报告。未代签成员、未调用模型 API 生成候选，密码和令牌不进入源码或提交包。


## 记录 001：理解课程项目与制定 E2 工作计划

- 日期：2026-09-20
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：阅读 E2、E3 课件及四篇实验论文，梳理 A06 的工作边界和 E2 交付物。
- AI 建议摘要：将四项服务统一建模为异步 Job；FULL_CHECK 固定仓库提交和构建配置；INCREMENTAL_CHECK 强制携带历史实际依赖图、基线提交和配置；系统失败与 MD/RD 发现分开表达。
- 人工判断：采纳异步 Job、完整提交 SHA、`configuration_id`、产物引用和失败/发现分离。
- 验证方式：逐页对照 E2/E3 PPT；核对 BuildChecker 和 EChecker 论文的输入、核心步骤与输出；将交接方案标为提案。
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

## 记录 003：公共异步 Job 与 Artifact 契约

- 日期：2026-09-20
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：定义四类服务共享的状态、仓库版本、构建配置、产物、finding 和系统错误结构。
- AI 建议摘要：完整 SHA 使用严格正则；`configuration_id` 作为图可比较性的必要条件；终态通过 Schema 约束 `SUCCEEDED` 有输出，`FAILED`/`TIMED_OUT` 有系统错误；所有大文件使用可追溯 Artifact 引用。
- 人工判断：采纳；约定 `artifact://` 语义和必要元数据；Artifact 下载协议列为双方待确认事项。
- 验证方式：使用 Python 解析 JSON，遍历检查本地 `$ref`、正则表达式和四种任务枚举；运行 `git diff --check`。
- 关联产物：`contracts/schemas/common.schema.json`、`docs/e2/INTERFACE_CONTRACT.md`、`docs/e2/adr/0001-asynchronous-job-and-artifact-reference.md`。

## 记录 004：生成 A06 → B06 的真实 MISSING 交接样例

- 日期：2026-09-21
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：根据 B06 请求提供包含真实仓库、完整 SHA、构建配置、Makefile 位置、判断依据和可公开读取 URI 的 MISSING 报告。
- AI 建议摘要：先提交可复现 fixture 固定被测 SHA，再提交报告；人工基线标记为 `INSTRUCTOR_ORACLE`；使用不可变 Git 标签发布 Raw URI；实际运行增量与 clean build 验证行为差异。
- 人工判断：采纳，报告来源标记为 `INSTRUCTOR_ORACLE`。
- 验证方式：在 Ubuntu 22.04 WSL2 中运行 `verify.sh`，得到增量输出 1、clean 输出 2；通过公网 HTTPS 读取报告和证据。发现 Gitee Raw 返回 `text/plain` 后保留 v1 标签并发布修正后的 v2。
- 关联提交：`f104b5bc7f4044a119d1b46aab5d64e70cf89de8`、`73c6a6f0a0f8c70c0e44d7fef5529514f8ff3eb4`、`34683cbf8ef126d2ce299aac4137b5613564e86c`。

## 记录 005：独立评审 B06 REPAIR 契约包

- 日期：2026-09-23
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：验证 B06 固定标签的请求、成功结果、拒绝样例和产物，并决定是否作为联调基线。
- AI 建议摘要：不得只采信 B06 的 21/21 声明；应锁定标签提交，独立下载全部资源，核对 SHA-256、大小、commit/configuration/finding 一致性，并将 Patch 应用到 A06 固定提交实际运行。
- 人工判断：采纳 `input.configuration`、finding 摘要、`REPAIR_7001` 至 `REPAIR_7004`、匿名 Raw 访问及 `e2-contract-v1` 基线；接受 `MANUAL_REFERENCE` 与 `NOT_RUN` 的当前语义。
- 验证方式：B06 原校验脚本独立重跑为 21/21；A06 的 `scripts/validate_b06_interop.py` 为 22/22；补丁在 Ubuntu 22.04、GNU Make 4.3、GCC 11.4.0 上使增量输出由旧值 1 修复为 2。
- 发现与处理：B06 的 shell 验证脚本在 Windows 检出时可能为 CRLF；规范为 LF 后完整通过。该问题列为换行符配置建议；契约评审结论为接受。

## 记录 006：BuildChecker FULL_CHECK 接口契约与样例

- 日期：2026-09-21。
- 使用者：王胜晟。
- 工具：OpenAI Codex；按 Superpowers 的设计、计划、测试先行和独立代码复核流程工作。
- 提示摘要：在独立 Git 分支完成 A06 的 E2 BuildChecker 部分；设计和实施计划使用中文；定义可检查的请求、Job、图与错误报告样例，并说明 DRAFT 到 BuildChecker 的交接。
- AI 建议摘要：`FULL_CHECK` 请求固定完整提交 SHA、镜像、构建配置和 clean/build 命令；成功 Job 引用实际图、声明图和错误报告；MD/RD 放在成功分析的报告中，执行失败放在系统 `error` 中；通过本地 JSON Schema 校验和跨文件检查验证样例。
- 人工采纳与修改：设计经当前操作者确认；使用实际 Git 分支 `feat/full-check-contract`；流程文档改为中文。镜像、命令和产物读取规则记录为 B06 交接提案。
- 验证方式与结果：Codex 检查源码、Schema 与样例之间的字段关系；运行 `& .\.venv\Scripts\python.exe contracts/examples/full-check/validate_examples.py`，最终 16 项通过；运行 `git diff --check cf0fe7d..HEAD` 通过。独立复核发现 `TIMED_OUT` 曾错误接受 `EXEC_4001`，回归检查先复现失败，再补充约束使其通过。样例中的图和发现用于接口演示。
- 关联提交：`a2f9edc`、`64168a4`、`3c27647`、`ff56830`、`7062477`；关联文件：`contracts/schemas/full-check.schema.json`、`contracts/schemas/error-report.schema.json`、`contracts/examples/full-check/`、`docs/e2/BUILDCHECKER_CONTRACT.md`、`docs/e2/DRAFT_TO_BUILDCHECKER.md`。

## 记录 007：设计 EChecker 增量检测与基线拒绝契约

- 日期：2026-09-25
- 使用者：王自宽
- 工具：ZCode 客户端（模型 `deepseek/deepseek-flash`）
- 任务：从 EChecker 论文思路和 E2 课件提炼 `INCREMENTAL_CHECK` 的输入输出、基线校验条件、变化报告与 MDFixer 交接范围。
- AI 建议摘要：基线必须同时携带上一提交的实际依赖图与检测报告；基线提交、基线配置与当前提交必须一致，否则返回 `BASELINE_2001` 至 `BASELINE_2003`；变化报告用新增、消除、保持不变三个数组表达，消除的发现保留基线提交；只把当前提交上的 MISSING 发现交给 MDFixer。
- 人工判断：采纳结构，并作两处修改。其一，课件用字符串 `actual_graph_uri` 表示基线图，本契约改为完整 Artifact 引用，使基线能绑定生产任务、提交与配置，否则“基线属于 C0”无法核对。其二，把“同一次基线任务的两个产物必须同源”单独列为拒绝条件。明确拒绝“基线不匹配时自动改为全量检测”的备选方案：同一端点返回两种来源的结果会让“消除的发现”无法被下游信任，理由记入 ADR-0003。
- 验证方式：为三个 Schema 编写 `contracts/examples/incremental-check/validate_examples.py`，从本仓库离线加载 Schema；样例中的发现由实际图与声明图的差集**重新推导**，变化三类与两份报告做集合核对，`32` 项检查全部通过；另用两次内存篡改（改动产物引用的配置、把一个新增发现挪进保持不变）确认一致性断言能够拒绝错误分类和配置。
- 关联提交：`159e2ccf93371ef1bb3cf1112b42745c2e8f44ff`、`d5758acbd36cf4d01c2c813cfeebfb5e81d3cddf`、`7ee8d39e389a898a685e43c3dc30235d4440c90e`、`466bb29999d337e1b7c03d366a1ceaa12fa72238`。
- 关联产物：`contracts/schemas/incremental-check.schema.json`、`contracts/schemas/delta-report.schema.json`、`contracts/examples/incremental-check/`、`docs/e2/ECHECKER_CONTRACT.md`、`docs/e2/ECHECKER_TO_MDFIXER.md`、`docs/e2/adr/0003-baseline-compatibility.md`。

## 记录 008：集成两位成员分支并建立仓库级校验入口

- 日期：2026-09-26
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：审查并合并 `feat/full-check-contract` 与 `feat/incremental-contract`，保留真实作者历史，解决共享记录冲突并建立 E2 统一校验命令。
- AI 建议摘要：使用非压缩合并保留组员提交；在合并后的公共 Schema 上重新运行两套专项校验；统一入口默认执行可重复的离线检查，仅在 `--online` 时验证 B06 固定标签和远端产物。
- 人工判断：采纳。冲突处理同时保留三位成员记录和已接受的 B06 REPAIR 基线；修正 BuildChecker 文档移动后的相对链接，保留组员原始提交。
- 验证方式：合并后的 FULL_CHECK 16 项、INCREMENTAL_CHECK 32 项检查全部通过；随后运行 `python scripts/validate.py` 与 `python scripts/validate.py --online` 做项目级回归。
- 关联提交：`7e1f260488d053dd99ccde9a99d555d109c0a45a`、`9debd58e126907d5327740fbe111ddc0999c179b`；关联产物：`scripts/validate.py`、`requirements-dev.txt`、`CONTRIBUTIONS.md`。

## 记录 009：独立评审 B06 DRAFT 交接样例

- 日期：2026-09-26
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：锁定 B06 固定标签，检查 DRAFT 请求、成功/失败结果、Dockerfile、构建与运行日志、镜像标识，并判断能否映射为 FULL_CHECK 输入。
- AI 建议摘要：将 REPAIR 与 DRAFT 分开裁决；核对固定提交和 Raw 资源后，逐项检查公共 Job 格式、功能输出一致性、镜像可取得性、环境字段和日志读取方法。
- 人工判断：采纳 `CHANGES_REQUESTED`，分别记录 REPAIR 与 DRAFT 的评审结论。
- 验证方式：固定标签与提交可匿名克隆，九项 Raw 资源均返回 HTTP 200；A06 在 WSL2 执行 `make && ./hello` 得到 `hello DevOps`；对照公共 Schema 发现 DRAFT 文件未被 B06 校验器覆盖且结构不兼容；核对日志字节确认其为 UTF-16LE/CRLF。
- 关联产物：`contracts/baselines/b06-draft-e2-contract-v1-review.json`、`docs/e2/adr/0004-request-changes-b06-draft-contract.md`、`docs/e2/PAIRING_LOG.md`。

## 记录 010：复评并接受 B06 DRAFT v3

- 日期：2026-09-26
- 使用者：蔡利扬
- 工具：OpenAI Codex
- 任务：独立验证 B06 `e2-draft-contract-v3` 的 Schema、样例、Artifact、固定 GHCR 镜像及 DRAFT → FULL_CHECK 映射，并作最终接受决定。
- AI 建议摘要：从全新标签克隆运行离线校验；逐字节核对所有 Raw Artifact；使用匿名 Registry API 校验 manifest、config 和全部 layer；用实际 FULL_CHECK 请求固化字段转换。
- 人工判断：采纳并接受 v3。五份 Raw 资源由主机 HTTP 客户端独立核验，WSL 连接问题归入评审环境记录。
- 验证方式：Python 离线 30/30、PowerShell 离线 30/30；五份 Raw Artifact 全部 HTTP 200 且哈希/大小一致；GHCR 7 个 blob、98,951,002 字节全部通过；FULL_CHECK 映射样例通过 A06 Schema。
- 关联产物：`contracts/baselines/b06-draft-e2-contract-v3.json`、`contracts/examples/interop/a06-b06/full-check-from-draft-v3.json`、`docs/e2/adr/0005-accept-b06-draft-contract-v3.md`。

## 记录 011：2026-10-08 BuildChecker E4 骨架接入

- 使用者：王胜晟（学号 241880099）；工具：OpenAI Codex。
- 使用基础：王自宽 `origin/feat/incremental-contract` 的 E4 骨架。
- AI 分工：Astra 审阅接入方案和代码，主代理实现 BuildChecker 及公共环境接入。
- 修改：真实 E3 Make/strace 冒烟、13 项失败/证据保护测试、镜像参数化、管道失败传播、串行留证据、超时停止与清理容器、扫描未完成返回非零码。
- 实际验证：`make SERVICE=buildchecker STUDENT_ID=241880099 all` 通过；容器内单元测试 13 passed，5 项冒烟检查通过并输出 1；扫描源码/Git 历史/Docker 构建命令 PASS；临时假 Key 的真实扫描返回 FAIL 且日志掩码，临时文件已移除。
- 关联产物：`docs/e4/BUILDCHECKER_ENVIRONMENT.md`、`services/buildchecker/`、本轮 `evidence/e4/`。
- 共享环境回归：EChecker 镜像构建成功、原测试 14 passed、合法 JSON 冒烟 11/11。

## 记录 012：2026-10-08 改用正式 E4 实验包

- 使用者：王胜晟（241880099）；工具：OpenAI Codex。
- 人工决定：采用 `E4实验包/A-buildchecker`。
- 修改：接入正式 BuildChecker 服务、样本和环境文件，更新运行说明、任务进度及来源哈希。
- 进度：模板接入完成；服务器运行、假 Key 验证和双人对照待完成。

## 记录 013：2026-10-08 A06 服务器运行

- 使用者：王胜晟（241880099）；工具：OpenAI Codex。
- 执行：在 `/root/241880099/buildchecker` 克隆个人工作目录，设置本地 Git 身份并运行正式 E4 模板。
- 修正：Debian 软件包下载源改为阿里云；历史证据日志按原始字节保存。提交 `6ead2b481d3e487e2b3da2939b18c930c76acceb`。
- 验证：`make all` 退出码 0，3 项测试通过，冒烟 passed 为 true、app_output 为 1，密钥扫描通过；假 Key 检出并掩码，清理后扫描通过。
- 记录：服务器 `work/20261008-185405/`，本地 `work/server-e4-20261008/`。
- 进度：另一名组员独立重跑对照待完成。

## 记录 014：2026-10-25 E5 原始复现

- 使用者：王胜晟（241880099）；工具：OpenAI Codex。
- 任务：按 A 轨道学生包完成 E5 Make/strace 原始复现。
- 采用：沿用学生包 E5 采集命令及现有 E4 镜像，新增独立结果目录、输入哈希和环境记录。
- 实际执行：云服务器构建退出码 0、输出 1；集中验收七项通过，人工对照得到 MD(main.o, config.h)、RD(main.o, unused.h)。
- 产物：`experiments/e5/reproduce.sh`、`docs/e5/REPRODUCTION.md`、`evidence/e5/20261025T084436Z/`。
- 追加测试与审查：修复新父目录首次运行，明确成功只读打开的观测方法；服务测试 3 passed，完整复跑和重复目录保护通过，29 个历史记录文件哈希一致。

## 记录 015：2026-10-25 E06 自动检测

- 使用者：王胜晟（241880099）；工具：OpenAI Codex，Astra 负责方案比较与设计检查，Sol 负责实现接入。
- 参考：GitHub nandor/mkcheck 的构建进程和文件图思路；采用课程 A 轨道的 strace/Make 教学实现。
- 修改：接入 full-check CLI、课程分析器与解析测试，新增 E06 运行入口、独立修复副本、版本与运行记录。
- 验证：15 项服务测试通过；原始样例精确两条发现，修复后为空；仅 Makefile 哈希变化；图边与原始 trace、Make 数据库一致；构建失败返回 FAILED。
- 产物：`docs/e6/IMPLEMENTATION.md`、`evidence/e6/20261025T090412Z/`；参考文件哈希见 `docs/e6/TEACHING_REFERENCE.json`。
- 提交前审查：Astra 定位 make -C 路径基准误报；修正 recipe 启动目录、补充相关回归；最终 16 项服务测试及真实子目录、原始样例与修复副本回归通过。

## 记录 016：2026-10-25 E7 门禁

- 使用者：王胜晟（241880099）；Astra 检查门禁设计与故障判定，Sol 接入课程门禁与平台无关 CI 脚本。
- 修正：固定镜像 ID，要求故障场景 clean 成功，补充 clean 超时误判及 CLI 参数回归。
- 实际验证：17 项服务测试与 7 项独立判定测试通过；正常/故意失败/恢复退出码为 0/1/0，超时容器清理完成。
- 产物：`docs/e7/IMPLEMENTATION.md`、`evidence/e7/20261025T094247Z/`。
- 进度：Gitee 流水线和强制合并实验待平台页面操作恢复后接入。

## 后续记录模板

每次使用 AI 产生或修改设计时补充：日期、使用者、任务、提示摘要、AI 建议、采纳/修改/拒绝理由、人工验证方式、关联提交 SHA。
# E8–E10 补充记录：王自宽 / 241880504

2026-11-03 使用 OpenAI Codex 完成 EChecker 教学实现扩展、服务器实验及提交包整理。课程参考代码、AI 生成内容、实际验证和未执行事项的完整边界见 [个人 AI 使用记录](docs/students/241880504/e8-e10/AI_USAGE.md)；实测源码 SHA 为 `536c881863dbb98555c0d4352473b2ff0f682386`。
# 2026-11-10：E11–E12 王自宽个人实验

使用 Codex 根据本地课程要求和个人职责完成课程代码导入、EChecker 当前 MD-only 交接验证、子目录适配、测试、服务器运行及提交材料整理。保留课程实现来源和本人新增代码的逐文件说明，见 `docs/students/241880504/e11-e12/AI_USAGE.md` 与 `TEACHING_SOURCE.json`。实际运行结果、网络构建失败和替代环境均按日志记录；未调用模型 API 生成 DRAFT 候选，未代签其他成员或把个人验证记为 B06 双方联调。
