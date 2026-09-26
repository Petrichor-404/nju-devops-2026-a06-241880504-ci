# EChecker 的 INCREMENTAL_CHECK 接口契约

状态：A06 的 E2 提案，待 B06 评审 MDFixer 交接。公共任务状态、错误码和 Artifact 定义见 [`INTERFACE_CONTRACT.md`](INTERFACE_CONTRACT.md)；基线拒绝策略见 [`adr/0003-baseline-compatibility.md`](adr/0003-baseline-compatibility.md)。专项 Schema 与样例分别在 `contracts/schemas/incremental-check.schema.json`、`contracts/schemas/delta-report.schema.json` 和 `contracts/examples/incremental-check/`。

## 1. 它检查什么

BuildChecker 在固定提交上做一次 clean build，得到该提交的完整实际依赖图。EChecker 处理的是**下一个提交**：它不重复一次全新的 clean build，而是以上一提交的实际依赖图为起点，只更新发生变化的部分。

按照 EChecker 论文的增量思路，在固定构建配置下：

1. 取基线提交 C0 的实际依赖图作为起点；
2. 在 C0 的构建状态之上切到当前提交 C1，执行增量构建；只被重新构建的目标才有新的文件访问记录；
3. 结合源码 include 变化（`#include` 增删）与 Makefile 规则变化，更新依赖图，得到 C1 的实际依赖图；
4. 用 C1 的 Makefile 声明关系（GNU Make 内部数据库）与实际图比较，得到 C1 的 MD/RD；
5. 与基线报告比较，把发现分成新增、消除、保持不变三类。

第 2 步是增量检测与全量检测的本质差异：**没有重建的目标，其依赖边沿用基线，本次构建不会产生它的文件访问证据**。因此“某条边消失”只能由源码或 Makefile 的变化推导，不能由“本次没有访问”推导。这正是基线必须来自确定提交和确定配置的原因。

本 E2 分支**只定义数据交换契约和样例**，没有实现进程追踪或增量图更新算法，也没有运行论文中的项目。

## 2. 请求必须说清什么

示例见 `contracts/examples/incremental-check/request-valid.json`。请求使用公共的 `schema_version`、`trace_id`、`idempotency_key` 和固定的 `job_type: INCREMENTAL_CHECK`；`input` 包含：

| 字段 | 含义 |
| --- | --- |
| `base_commit` | 基线提交的 40 位完整 SHA，对应 E2/E3 中的 C0。 |
| `repository.url`、`repository.commit`、`repository.subdirectory` | 仓库地址、**当前**提交的完整 SHA（C1）和项目根目录；省略子目录时按 `.` 理解。 |
| `runtime_environment.configuration_id` | 编译器、编译参数、环境等构建条件的稳定编号。基线、当前构建和输出图必须使用同一个编号。 |
| `runtime_environment.image` | 用来执行增量构建的镜像引用，当前专项请求必须提供。 |
| `runtime_environment.os`、`architecture`、`tool_versions` | 环境系统、架构和工具版本；前两项必填。 |
| `build.clean` | 清除构建产物的命令。EChecker 在无法取得 C0 构建状态、需要从基线提交重建初始状态时使用。 |
| `build.build` | 切换到当前提交后执行的**增量**构建命令。该命令不得先执行 `clean`，否则一次“增量检测”实际变成全量检测。 |
| `build.verify` | 可选的功能验证命令。 |
| `execution_policy.timeout_seconds` | 任务允许执行的最长时间。 |
| `baseline` | 基线来源，见下节。 |

### 2.1 基线为什么是对象，而不是一个 URI

E2 参考课件用 `baseline.actual_graph_uri` 这类字符串表示图的位置。A06 沿用该结构的位置和含义，但把它表达为完整的 Artifact 引用（公共契约第 6 条）：只有引用里带上 `producer_job_id`、`repository_commit` 和 `configuration_id`，接收方才能证明这张图**是谁在哪个提交、哪个配置下产生的**，否则“基线属于 C0”只是一句无法核对的声明。字段名相应从 `actual_graph_uri` 改为 `actual_graph` 引用对象。

| `baseline` 字段 | 含义 |
| --- | --- |
| `commit` | 产生该基线的提交，必须是 C0 的完整 SHA。 |
| `configuration_id` | 产生该基线的构建配置，必须与当前请求一致。 |
| `actual_graph` | 基线实际依赖图的 `ACTUAL_GRAPH` 引用：类型、URI、媒体类型、生产任务、提交、配置齐备。 |
| `error_report` | 基线检测报告的 `ERROR_REPORT` 引用。 |

基线需要**图和报告两个产物**：图用于更新依赖边，报告用于判断哪条发现是“消除”的。仅凭基线图重新推导基线发现需要基线声明图，会把 BuildChecker 的结论在 EChecker 里重复实现，并可能得到不一致的结果。两个引用应指向同一次基线检测任务。

基线请求**不包含**基线声明图：当前发现的 MD/RD 由当前提交的 Makefile 声明关系决定，EChecker 从当前仓库读取，不需要基线声明图。

## 3. 基线必须匹配，否则拒绝

服务在接受任务前核对四项一致性，任何一项不符都不执行分析：

| 检查 | 不通过时的错误码 |
| --- | --- |
| `baseline` 及其两个 Artifact 引用齐备 | `BASELINE_2001` |
| 两个引用来自同一次基线检测任务（`producer_job_id` 相同） | `BASELINE_2001` |
| `baseline.commit`、`baseline.actual_graph.repository_commit`、`baseline.error_report.repository_commit` 都等于 `base_commit` | `BASELINE_2002` |
| `baseline.configuration_id` 与两个引用的 `configuration_id` 都等于 `runtime_environment.configuration_id` | `BASELINE_2003` |
| Artifact 可读取、内容与引用元数据一致 | `ARTIFACT_6001` |

`base_commit` 与当前提交相同时没有增量，按 `REQUEST_1001` 拒绝。

拒绝时任务为 `FAILED`，只返回结构化系统 `error`。**不得**在基线不匹配时先执行 clean build 再把它写成一次增量结果，也不得跳过“消除”的发现继续输出变化报告：降级运行会让下游无法相信 `DELTA_REPORT` 里“某条错误已消除”的结论。确需全量结果时，调用方应另外创建 `FULL_CHECK` 任务。

## 4. Job 怎样表达结果

创建任务时服务返回它生成的 `job_id` 和 `QUEUED` 状态；本阶段不部署 HTTP 服务。检测完成后 `job-succeeded.json` 使用 `status: SUCCEEDED`，即使报告中有 MD/RD 也一样。`output` 必须包含：

| 字段 | 产物类型或意义 |
| --- | --- |
| `actual_graph` | `ACTUAL_GRAPH`：**更新后**的当前提交实际依赖图引用，供下一个提交继续作为基线。 |
| `error_report` | `ERROR_REPORT`：当前提交的 MD/RD 报告引用，含位置与证据。 |
| `delta_report` | `DELTA_REPORT`：新增、消除、保持不变的发现，以及依赖图的更新摘要。 |
| `finding_counts.current` | 当前提交的 `missing`、`redundant` 数量。 |
| `finding_counts.delta` | `added`、`removed`、`unchanged` 三类变化数量。 |
| `build_log` | 可选的 `BUILD_LOG` 引用，记录本次增量构建的追踪输出。 |

每个产物引用都要带 `producer_job_id`、`repository_commit`（当前提交）和 `configuration_id`。大图与日志保存在独立文件，Job 只返回引用。

若基线不匹配、环境不可用、增量构建命令失败、分析失败或超时，Job 使用 `FAILED` 或 `TIMED_OUT`，并填写结构化的系统 `error`。例如基线配置不一致使用 `BASELINE_2003`，超时必须使用 `EXEC_4002`。不能把未完成的检测写成一个成功的变化报告。

## 5. 变化报告怎样读

`delta-report.json` 分为三段。

### 5.1 上下文

`report_id`、`producer_job_id`、`base_commit`、`repository_commit`、`configuration_id` 和 `baseline` 六项，把这份报告锚定到一次具体的增量任务；`baseline` 复述请求里使用的那两个引用，便于下游独立复算。

### 5.2 依赖图更新摘要 `graph_update`

| 字段 | 含义 |
| --- | --- |
| `strategy` | `INCREMENTAL_TRACE`：在 C0 构建状态上做增量构建并追踪，正常路径；`BASELINE_REBUILD`：无法取得 C0 构建状态，先用 `build.clean` + C0 源码重建基线状态后再增量，需在文档或日志中说明原因。 |
| `current_graph` | 更新后图的 `ACTUAL_GRAPH` 引用；与 Job 的 `output.actual_graph` 一致。 |
| `baseline_edges`、`current_edges`、`retained_edges` | 基线边数、当前边数和两者都有的边数。 |
| `added_edges`、`removed_edges` | 每条边含 `target`、`dependency` 和 `reason`，`reason` 取值与源码 include 或 Makefile 规则变化对应。 |

`retained_edges = baseline_edges - removed_edges = current_edges - added_edges`，三者可相互核对。

### 5.3 发现的变化 `delta`

三个数组分别表示“当前提交有、基线没有”（`added`）、“基线有、当前提交没有”（`removed`）和“两次都有”（`unchanged`）。每条元素由 `delta` 标记、`finding` 对象和（新增/消除时必填的）`reason` 组成：

```json
{
  "delta": "REMOVED",
  "reason": {
    "kind": "SOURCE_INCLUDE_REMOVED",
    "description": "main.c 在 C1 删除了 old.h 的 include，实际图中该边随之消失。"
  },
  "finding": {
    "finding_id": "finding-old-missing",
    "type": "MISSING",
    "target": "main.o",
    "dependency": "old.h",
    "commit": "C0 的完整 SHA",
    "configuration_id": "gcc-O0-linux-amd64",
    "detector": "BUILDCHECKER",
    "evidence": [
      {
        "kind": "SOURCE_DIRECTIVE",
        "path": "main.c",
        "line": 3,
        "description": "在 C0 中 main.c 包含 old.h，因此生成 main.o 时读取了 old.h。"
      }
    ]
  }
}
```

`finding` 沿用公共定义，因此不必为变化报告重新定义发现字段。两条语义要点：

- **`removed` 发现的 `commit` 是基线提交 C0，不是当前提交。** 该发现只存在于基线报告里；若写成当前提交，下游会把它当成当前仍需修复的问题。
- `added` 与 `unchanged` 发现的 `commit` 是当前提交 C1，`detector` 为 `ECHECKER`：它们描述的是当前提交上的结论，即使结论与基线相同。

三条分区规则必须成立，由样例校验器核对：`added` 与基线报告无交集，`removed` 不在当前发现中，`unchanged` 等于两者交集；每条基线发现和当前发现都恰好出现在三类之一。

`unchanged` 常见于“本次没有重建、基线结论仍然成立”的场景（例如 Makefile 规则未变、该目标未受影响），此时报告中不写 `reason`，因为它不涉及变化。

## 6. 与 FULL_CHECK 和 MDFixer 的边界

- EChecker 报告中的 `detector` 是 `ECHECKER`；基线图和基线报告的检测器语义仍由产生它们的 `BUILDCHECKER` 决定。EChecker 不修改基线产物。
- 图文件沿用 FULL_CHECK 已发布的字段（`schema_version`、`graph_kind`、`repository_commit`、`configuration_id`、`producer_job_id`、`edges`），并已与 FULL_CHECK 负责人确认该格式可以共享。**该图格式目前尚无独立 Schema**：本分支的样例校验器只检查必需元数据和指定边，正式共享 Schema 应在两个契约合并后接入项目级 `scripts/validate.py`。
- 传给 B06 MDFixer 的内容和选择规则见 [`ECHECKER_TO_MDFIXER.md`](ECHECKER_TO_MDFIXER.md)：只有当前提交上的 `MISSING` 发现可以进入修复候选，`REDUNDANT` 和 `removed` 发现不得交接。

## 7. 本阶段的验收边界

样例校验通过，只证明请求、响应、变化报告的字段和跨文件一致性符合当前提案；它不证明 EChecker 检测器已实现、增量图更新算法正确，也不证明论文效果已复现。与 B06 的 MDFixer 交接仍是**待评审提案**，未获得对方确认；`BASELINE_2001` 至 `BASELINE_2003` 的拒绝行为由本组样例校验器和 ADR-0003 记录，尚未经过双方联调。
