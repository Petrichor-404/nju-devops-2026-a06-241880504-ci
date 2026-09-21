# BuildChecker 的 FULL_CHECK 接口契约

状态：A06 的 E2 提案，待 B06 评审环境交接。公共任务状态、错误码和 Artifact 定义见 [`e2/INTERFACE_CONTRACT.md`](e2/INTERFACE_CONTRACT.md)。专项 Schema 与样例分别在 `contracts/schemas/full-check.schema.json`、`contracts/schemas/error-report.schema.json` 和 `contracts/examples/full-check/`。

## 1. 它检查什么

BuildChecker 要找的是构建时的**实际依赖**与 GNU Make 中的**声明依赖**之间的差异。按照 BuildChecker 论文第 4 节的方法，需要在固定提交和构建配置下：

1. 清理旧构建结果，执行一次完整构建；追踪构建进程读取的文件和新生成的文件，得到实际依赖。
2. 读取 GNU Make 的内部数据库，取得目标和前置文件的声明关系，而不是只按文本解析 Makefile。
3. 对同一目标比较两类依赖：实际需要但未声明的是 MISSING；已声明但本次构建实际未用到的是 REDUNDANT。

项目外的系统头文件、系统库不参与本项目的 MD/RD 判断。实际实现还必须处理路径归一化与生成文件。本 E2 分支**只定义数据交换契约和样例**，没有实现进程追踪，也没有运行论文中的项目。

## 2. 请求必须说清什么

示例见 `contracts/examples/full-check/request-valid.json`。请求使用公共的 `schema_version`、`trace_id`、`idempotency_key` 和固定的 `job_type: FULL_CHECK`；`input` 包含：

| 字段 | 含义 |
| --- | --- |
| `repository.url`、`repository.commit`、`repository.subdirectory` | 仓库地址、40 位完整提交 SHA 和项目根目录；省略子目录时按 `.` 理解。 |
| `runtime_environment.configuration_id` | 编译器、编译参数、环境等构建条件的稳定编号；不同配置的依赖图不能直接比较。 |
| `runtime_environment.image` | 用来执行构建的镜像引用，当前专项请求必须提供。`image_digest` 可选，最终形式待 B06 确认。 |
| `runtime_environment.os`、`architecture`、`tool_versions` | 环境系统、架构和工具版本；前两项必填。 |
| `build.clean`、`build.build` | 清理旧结果和完整构建命令；各命令的 `argv` 是参数数组，工作目录默认为 `.`。 |
| `execution_policy.timeout_seconds` | 任务允许执行的最长时间。 |

缺少完整提交或镜像，以及把 `job_type` 写成别的任务类型，都应在请求校验时被拒绝。对应无效样例位于同一示例目录。

## 3. Job 怎样表达结果

创建任务时服务返回由它生成的 `job_id` 和 `QUEUED` 状态；本阶段不部署 HTTP 服务。完成检测后，`job-succeeded.json` 使用 `status: SUCCEEDED`，即使报告中有 MD/RD 也一样。`output` 必须包含：

| 字段 | 产物类型或意义 |
| --- | --- |
| `actual_graph` | `ACTUAL_GRAPH`：实际依赖图引用。 |
| `declared_graph` | `DECLARED_GRAPH`：声明依赖图引用。 |
| `error_report` | `ERROR_REPORT`：MD/RD 报告引用。 |
| `finding_counts.missing`、`finding_counts.redundant` | 两类发现的数量；都为零也表示一次正常完成的检查。 |
| `build_log` | 可选的 `BUILD_LOG` 引用。 |

每个产物引用都要带 `producer_job_id`、`repository_commit` 和 `configuration_id`。大图与日志保存在独立文件，Job 只返回引用；`artifact://` 如何读取还需双方商定。

若环境不可用、clean/build 命令失败、分析失败或超时，Job 使用 `FAILED` 或 `TIMED_OUT`，并填写结构化的系统 `error`。例如 `job-failed.json` 中 clean build 失败使用 `EXEC_4001`；状态为 `TIMED_OUT` 时必须使用 `EXEC_4002`。不能把未完成的检测写成一个成功的 MD/RD 报告。

## 4. 图和报告怎样读

`actual-graph.json` 与 `declared-graph.json` 均为 JSON。两者记录 `schema_version`、`graph_kind`、`repository_commit`、`configuration_id`、`producer_job_id` 和 `edges`。每条边有 `target` 与 `dependency`，表示“生成 target 需要 dependency”；路径相对于项目根目录，不以系统绝对路径交接。

在教学样例中，实际图含 `main.o -> config.h`，声明图却没有，所以 `config.h` 是 MISSING；声明图含 `main.o -> unused.h`，实际图却没有，所以 `unused.h` 是 REDUNDANT。两图都包含 `main.o -> main.c`，这条边没有错误。

`error-report.json` 将发现写成独立数组。每条发现说明类型、目标、依赖、提交、构建配置、检测器 `BUILDCHECKER` 和至少一条证据。样例中的 MISSING 使用文件访问证据，REDUNDANT 使用 Make 声明位置证据。此报告是**成功运行后的检测结果**，与 Job 的系统 `error` 不同。

JSON Schema 能检查单份数据的字段结构；图、报告、Job 是否指向同一提交、配置和生产任务，需要额外的跨文件校验。示例校验脚本执行了这项核对。EChecker 将来消费实际图时，共享图格式还需由 A06 两位专项负责人确认。

## 5. 本阶段的验收边界

样例校验通过，只证明请求、响应、报告和交接字段符合当前提案；它不证明 BuildChecker 检测器已实现或论文效果已复现。与 B06 的镜像格式、产物读取方式、构建命令归属仍按 [`DRAFT_TO_BUILDCHECKER.md`](DRAFT_TO_BUILDCHECKER.md) 记录为待确认事项。
