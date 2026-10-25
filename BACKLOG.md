# A06 项目 Backlog

状态取值：`TODO`、`IN_PROGRESS`、`BLOCKED`、`DONE`。

## E2：需求与接口契约

| ID | 优先级 | 任务 | 负责人 | 产物 | 验收条件 | 状态 |
|---|---|---|---|---|---|---|
| E2-01 | P0 | 建立仓库与真实协作规则 | 蔡利扬 | README、TEAM_TASKS | 三位成员职责、分支、文件边界明确 | DONE |
| E2-02 | P0 | 定义公共异步 Job 模型 | 蔡利扬 | `common.schema.json` | 四类任务、六种终态、输入输出与错误可表达 | DONE |
| E2-03 | P0 | 定义 HTTP 接口 | 蔡利扬 | `openapi.yaml` | 四个创建端点返回 202，一个查询端点返回任务状态 | TODO |
| E2-04 | P0 | 定义 FULL_CHECK 契约 | 王胜晟 | Schema、样例、说明 | 固定提交与配置，可返回实际图、声明图和 MD/RD | DONE |
| E2-05 | P0 | 定义 INCREMENTAL_CHECK 契约 | 王自宽 | Schema、样例、ADR | 缺基线或基线不匹配时拒绝，可返回变化报告 | DONE |
| E2-06 | P0 | 定义错误报告与证据 | 王胜晟 | `error-report.schema.json` | MD/RD 与系统失败分离，发现绑定提交和证据 | DONE |
| E2-07 | P0 | 定义增量变化报告 | 王自宽 | `delta-report.schema.json` | 新增、消除、保持发现可区分 | DONE |
| E2-08 | P0 | 实现契约校验 | 蔡利扬 | `scripts/validate.py` | 有效样例通过；错误 job_type、缺基线、配置不匹配被拒绝 | DONE |
| E2-09A | P0 | 评审 B06 REPAIR 契约 | 蔡利扬 | 基线清单、ADR、独立校验 | REPAIR 请求、成功结果、拒绝结果和产物全部验证 | DONE |
| E2-09B | P0 | 评审 B06 DRAFT 交接 | 蔡利扬、王胜晟 | DRAFT 输入输出样例与 ADR | 镜像、构建命令、验证命令和日志访问方式确认 | DONE |
| E2-10 | P1 | 整理个人贡献证据 | 全员 | CONTRIBUTIONS | 每人提交 SHA、作者、产物和验证结果可追溯 | DONE |

E2-04 至 E2-07 的产物为契约、样例和 ADR，已通过专项校验。E2-08 的仓库级入口统一运行两套专项校验，`--online` 追加 B06 REPAIR 联网回归。E2-09B 在 ADR-0005 接受 B06 `e2-draft-contract-v3`。

## E3：并行测试基线

| ID | 优先级 | 任务 | 负责人 | 产物 | 验收条件 | 状态 |
|---|---|---|---|---|---|---|
| E3-01 | P1 | MD/RD 人工样本 | 王胜晟 | fixtures、人工报告 | config.h 为 MD，unused.h 为 RD，行为可复现 | DONE |
| E3-02 | P1 | C0/C1/C2 增量样本 | 王自宽 | 三次真实提交、预期变化 | SHA、配置、增量与 clean 输出完整保存 | TODO |
| E3-03 | P1 | 基线运行器与证据目录 | 蔡利扬 | 脚本、README、日志结构 | 新目录运行，不覆盖历史证据 | TODO |

## E4：BuildChecker 正式模板接入（本分支）

来源：`E4实验包/A-buildchecker`。

| ID | 任务 | 产物 | 状态 |
|---|---|---|---|
| E4-BC-01 | 接入正式 A 模板 | BuildChecker 服务、Dockerfile、Compose、Makefile、依赖锁、环境脚本和样本 | DONE |
| E4-BC-02 | 服务器构建、测试、冒烟 | env.json、build.log、image.json、toolchain.lock、test.log、smoke.json | DONE |
| E4-BC-03 | 密钥检查与假 Key 验证 | secret-scan.txt、假 Key 检出与清理记录 | DONE |
| E4-BC-04 | 另一名组员重跑对照 | 同一源码 SHA、两人的成功证据目录、结果比较 | TODO |

## E5：BuildChecker 原始复现

| ID | 任务 | 负责人 | 产物 | 状态 |
|---|---|---|---|---|
| E5-BC-01 | 服务器 Make/strace 原始复现 | 王胜晟 | 采集脚本、原始 trace、Make 数据库与复现报告 | DONE |
| E5-BC-02 | 测试与审查 | 王胜晟 | 三项服务测试、完整复跑、目录保护、文件哈希与审查记录 | DONE |

## E06：BuildChecker 教学 MVP

| ID | 任务 | 负责人 | 产物 | 状态 |
|---|---|---|---|---|
| E06-BC-01 | 方案比较与设计 | 王胜晟 | 方案、支持范围和模块数据流 | DONE |
| E06-BC-02 | full-check 与运行入口 | 王胜晟 | 分析器、CLI、独立修复副本、图和 JSON 报告 | DONE |
| E06-BC-03 | 集中验收与报告 | 王胜晟 | 15 项服务测试、修复前后检测、原始图对照、失败状态与实施报告 | DONE |

## E7：测试与 CI 门禁

| ID | 任务 | 负责人 | 产物 | 状态 |
|---|---|---|---|---|
| E7-BC-01 | 八项门禁与独立判定 | 王胜晟 | 门禁脚本、补充测试和固定镜像 ID | DONE |
| E7-BC-02 | 统一 CI 入口与服务器验收 | 王胜晟 | 正常/故意失败/恢复结果、日志及归档 | DONE |
| E7-BC-03 | Gitee 流水线与强制合并实验 | 王胜晟 | 运行链接、保护规则、拒绝与合并记录 | TODO |
