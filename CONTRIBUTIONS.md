# 个人贡献记录

## 蔡利扬 241880538：E11–E12（2026-11-12）

在 cc77ab5 主线上以合并提交 f371036 纳入王自宽已发布的 E11–E12 历史，保留作者和原有全部成员测试。本人提交 4d6f14b 实现 API 入队校验、稳定 trace、超时传播及 6 项独立测试；57bb30f 维护头文件移除版本；68c9a68/4905862 增加并修正个人 E2E 和 Gitee 原生门禁；1594c6e 以 B06 固定公开实现复核本轮实际报告；4d4a7d0 修正共享验收脚本执行身份。六链路正式验收对应 4d4a7d0 完整 SHA，报告和源码身份分别归档。原始记录、真实数据来源和参与边界见 docs/students/241880538/e11-e12/个人报告.md。


本文件按实际 Git 作者记录提交，并补充当前工程进度。`duomaameng <duomaameng@qq.com>` 对应王胜晟，`petrichor <3065949840@qq.com>` 对应王自宽；下表同时保留实际 Git 作者以便核对。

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
| 王胜晟（同上） | 同上 | `ff56830d3589e789929a0694d98ee3cb18849b4a` | 说明 BuildChecker 契约和 DRAFT 交接提案 | `docs/e2/BUILDCHECKER_CONTRACT.md`、`docs/e2/DRAFT_TO_BUILDCHECKER.md` | 对照 Schema 与样例；交接方案状态为提案。 |
| 王胜晟（同上） | 同上 | `70624772ae3aaf584b6452a206c378c1275df2b8` | 约束 TIMED_OUT 必须使用 `EXEC_4002` | FULL_CHECK Schema、校验器、说明 | 回归检查先失败后通过；最终校验覆盖此约束。 |
| 王胜晟（同上） | 同上 | `2b753d0d16eb156bf2b153c8458f5242c2ecc28b` | 忽略本地流程文件并停止跟踪两份流程文档 | `.gitignore`、`docs/superpowers/` | `git check-ignore` 确认规则生效，本地文件保留。 |
| 王自宽（`petrichor <3065949840@qq.com>`） | `feat/incremental-contract` | `159e2ccf93371ef1bb3cf1112b42745c2e8f44ff` | 提炼并写定 EChecker 的 `INCREMENTAL_CHECK` 契约：基线两个产物、四项一致性核对、拒绝而非降级 | `docs/e2/ECHECKER_CONTRACT.md`、`docs/e2/adr/0003-baseline-compatibility.md` | 见文末分支验证：样例校验覆盖本契约的拒绝规则。 |
| 王自宽（同上） | 同上 | `d5758acbd36cf4d01c2c813cfeebfb5e81d3cddf` | 定义增量请求与 Job、变化报告两类 Schema，含“拒绝的基线不得带输出”约束 | `contracts/schemas/incremental-check.schema.json`、`contracts/schemas/delta-report.schema.json` | 三个 Schema 通过 `check_schema`，跨文件 `$ref` 可解析。 |
| 王自宽（同上） | 同上 | `7ee8d39e389a898a685e43c3dc30235d4440c90e` | 建立 C0→C1 样例集与校验器：有效/无效请求、Job 终态、图、报告、变化报告、修复候选 | `contracts/examples/incremental-check/`（28 个文件） | `python contracts/examples/incremental-check/validate_examples.py` 输出 32 项 PASS。 |
| 王自宽（同上） | 同上 | `466bb29999d337e1b7c03d366a1ceaa12fa72238` | 写定 EChecker → MDFixer 交接提案与五个待确认决定 | `docs/e2/ECHECKER_TO_MDFIXER.md` | 对照 B06 已接受基线的 REPAIR 请求字段；标记为未获 B06 确认。 |

### 分支验证

- 王胜晟分支：在 `505968f` 执行 `python contracts/examples/full-check/validate_examples.py`，16 项契约样例及一致性检查通过。

### 王自宽分支验证（`feat/incremental-contract`）

- 王自宽提交作者为 `petrichor <3065949840@qq.com>`；分支从 `359aaee` 的 `main` 建立。
- 分支校验命令：`python contracts/examples/incremental-check/validate_examples.py`，输出 `32 checks passed`。
- 校验内容：三个 Schema 合法且跨文件 `$ref` 可解析；一个有效请求通过，三个请求被 Schema 拒绝，五个请求被基线一致性规则按 `BASELINE_2001`、`BASELINE_2002`、`BASELINE_2003`、`REQUEST_1001` 拒绝；三个有效 Job 通过、三个无效 Job 被拒绝；两份报告中的发现由实际图与声明图的差集**重新推导**得到；新增、消除、保持不变三类恰好划分两份报告；消除的发现保留 C0 提交与基线检测器；图更新摘要与两张图的差集一致（`3 - 1 = 4 - 2 = 2` 条保留边）；修复候选只含当前提交的 MISSING 发现，两个反例分别因含 REDUNDANT、含 C0 发现被拒绝；篡改配置的产物引用和篡改分类的变化报告都会被拒绝。
- 上述结果来自 EChecker 契约样例校验。
- 两个分支合并后，`ERROR_REPORT` 文档格式以 FULL_CHECK 契约为准；后续把共享图格式和两个专项校验接入项目级 `scripts/validate.py`（`E2-08`）。

## 合并请求记录

| 合并请求 | 作者 | 审核者 | 校验命令与结果 | 合并提交 |
|---|---|---|---|---|
| 远端功能分支直接合并 | 王胜晟 | 蔡利扬 | FULL_CHECK 专项校验 16/16 | `7e1f260488d053dd99ccde9a99d555d109c0a45a` |
| 远端功能分支直接合并 | 王自宽 | 蔡利扬 | INCREMENTAL_CHECK 专项校验 32/32 | `9debd58e126907d5327740fbe111ddc0999c179b` |

## 2026-10-08：王胜晟 BuildChecker E4 接入

- 复用来源：王自宽增量分支的 E4 公共骨架和 EChecker 文件。
- 新增工作：BuildChecker CLI、单元测试和 E3 MD/RD 真实构建/跟踪冒烟；共享 Dockerfile/Compose 服务接入；修正日志管道的退出码、超时清理和密钥扫描未完成状态。
- 验证：`make SERVICE=buildchecker STUDENT_ID=241880099 all`，环境自检 0 告警、容器内 13 项测试通过、冒烟 5 项通过且 app 输出 1、三处密钥规则扫描 PASS；假 Key 负例真实检出且输出掩码。
- 提交身份：本仓库 local `241880099 <duomaameng@qq.com>`。
- 源码记录：本轮证据保存运行时 HEAD、工作区状态和源码哈希。
- 公共环境回归：EChecker 镜像构建与原 14 项测试通过，冒烟 JSON 可解析且 11/11。

## 2026-10-08 正式 E4 模板接入

- 负责人：王胜晟（241880099）。
- 来源：`E4实验包/A-buildchecker`；文件哈希见 `docs/e4/TEMPLATE_SOURCE.json`。
- 工作：接入正式 BuildChecker 服务及环境文件，更新操作说明和任务进度。
- 进度：服务器运行、假 Key 验证和双人对照待完成。

## 2026-10-08 A06 服务器运行

- 负责人：王胜晟（241880099）。
- 源码提交：`6ead2b481d3e487e2b3da2939b18c930c76acceb`。
- 工作：修正 Debian 下载源，在个人服务器目录运行正式模板，验证假 Key 检出与清理。
- 结果：make all 退出码 0；3 项测试通过；冒烟输出 1 且 passed 为 true；密钥扫描通过。
- 记录：`/root/241880099/buildchecker/work/20261008-185405/`，本地 `work/server-e4-20261008/`。
- 进度：另一名组员重跑对照待完成。

## 2026-10-25：E5 原始复现与测试

- 负责人：王胜晟（241880099）。
- 工作：新增 E5 Make/strace 采集脚本、复现报告与原始记录；修复新父目录首次运行问题。
- 验证：服务器 E5 构建退出码 0、输出 1，七项验收通过；现有服务测试 3 passed，重复目录保护通过，29 个历史文件哈希一致。
- 记录：`docs/e5/REPRODUCTION.md`、`docs/e5/REVIEW.md`、`evidence/e5/`。
- 提交定位：`git log --format="%H %an <%ae> %s" -- experiments/e5/reproduce.sh`。

## 2026-10-25：E06 自动检测

- 负责人：王胜晟（241880099）。
- 工作：基于课程参考接入 full-check CLI、进程与图分析、独立修复副本和 Docker 运行入口，补齐设计、运行与实施文档。
- 验证：15 项服务测试通过；修复前两条发现、修复后为空；输入仅 Makefile 改变；原始图与日志逐项对应；构建失败状态符合预期。
- 记录：`docs/e6/IMPLEMENTATION.md`、`evidence/e6/20261025T090412Z/`。
- 提交前审查：修复 make -C 子目录误报，16 项服务测试与真实构建回归通过；记录见 `docs/e6/REVIEW.md`。

## 2026-10-25：E7 门禁实现

- 负责人：王胜晟（241880099）。
- 工作：接入课程八项门禁、固定镜像 ID、修正故障阶段判定，新增 CI 脚本与两项回归。
- 验证：17 项服务测试、7 项独立判定测试通过；正常/故意失败/恢复结果符合预期，超时容器清理完成。
- 记录：`docs/e7/IMPLEMENTATION.md`；平台流水线与强制合并实验为下一项。

## 填写规则

1. 使用 `git rev-parse HEAD` 获取完整提交 SHA。
2. “工作内容”描述设计或实现结果，不写“完成任务”等空泛文字。
3. “验证结果”必须包含实际执行的命令和结果摘要。
4. 团队讨论形成的共同决定写入 ADR；各自实现仍按提交作者记录。
5. 本文件自身的更新提交无法在同一次提交中写入自己的最终 SHA；使用 `git log --format="%H %an <%ae> %s" -- CONTRIBUTIONS.md` 核对。
# E8–E10：王自宽（241880504）

- 实测源码提交：`536c881863dbb98555c0d4352473b2ff0f682386`；作者使用已有仓库身份 `241880504 <241880504@localhost>`。
- 个人分支：`student/241880504/e8-e10`；基于远端 main 的 E7 集成结果。
- 产物：`labs/e8e10/` 中的 EChecker 扩展、13 项个人测试、分步实验与修复前后取证脚本，`ci/run_e8e10.sh`，以及 `docs/students/241880504/e8-e10/`。
- 验证：服务器镜像内 20 项测试、30 行标准场景、10 行个人扩展通过；真实 BuildChecker 基线/动态重检通过；当前 MISSING-only 与陈旧报告拒绝通过。完整版本、原始证据和教学代码边界见个人报告。
- 平台：使用用户确认的 Gitee；不将服务器执行伪记为 GitHub Actions，不代签其他成员贡献。

## 2026-11-10：王自宽 E11–E12（241880504）

- 个人分支：`student/241880504/e11-e12`，基点 `03e8ebefe4de9b30d92cff0664e71306087c20cd`；实测源码 `e23b406c3bd99a0e1dc2850acda73c78db81979c`。
- `085fe6f`：导入有来源标注的课程集成代码，增加基线图来源、目标动态对照、当前报告验证及 MD-only 交接、子目录适配、13 项个人测试和验收脚本。
- `7b0b556`、`539407b`：维护本组 C/Make 子项目的函数体变化与新增头文件引用两次真实提交，分别验证图复用和刷新。
- `f9f225d`：修复 E8/E11 unittest 模块重名；`d649c68`：新增 SSH 转发 API 客户端、接口契约及 ADR；`e23b406`：为镜像下载停滞增加可追溯的服务器现有工具构建路径。
- 实际结果：23 项 E11 测试、原 E8–E10 的 20 项回归、6 条端到端链路、8 项拒绝场景通过；E12 最终 MD=0、RD=1；API 下载16项产物逐一校验哈希，重启后 job/trace 不变。
- 证据：工作区 `submission/e11-e12`；代码来源、实际镜像和完整 Git SHA 见个人报告。E11-B 仅为课程适配器回放兼容验证，不代签 B06；跨组双方签收和平台 CI 未执行。用户明确授权后已推送个人分支；PR 创建因 Gitee API 401 及浏览器 URL 校验无法通过而未完成，正文与创建入口已归档。
