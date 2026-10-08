# E2 公共接口契约

状态：A06/B06 E2 基线 v1.0.0；REPAIR 与 DRAFT 交接已分别通过固定标签确认。

## 1. 适用范围

本契约定义 DRAFT、FULL_CHECK、INCREMENTAL_CHECK 和 REPAIR 四类耗时任务的公共语义。专项输入输出由各服务 Schema 定义，公共类型见 `contracts/schemas/common.schema.json`。

## 2. 不可破坏的约束

1. 所有仓库版本必须使用 40 位小写 Git commit SHA，不接受分支名、标签或短 SHA。
2. 检测结果必须绑定 `repository_commit` 和 `configuration_id`；不同构建配置的图不可直接比较。
3. `MISSING`、`REDUNDANT` 是成功分析产生的 finding；执行失败使用系统 error。
4. 大图、日志、Patch 和 Dockerfile 使用 Artifact 引用传递，不直接塞入 Job 响应。
5. 产物必须记录 `producer_job_id`；建议同时提供 SHA-256 完整性校验。
6. REPAIR 只消费当前提交上的 `MISSING` finding；遇到 `REDUNDANT` 必须拒绝。

## 3. 异步交互

```text
客户端 ──POST 创建任务──> 服务
客户端 <──202 + job_id── 服务
客户端 ──GET /v1/jobs/{job_id}──> 服务
客户端 <──状态、结果或错误── 服务
```

创建请求携带 `idempotency_key`。同一调用方在幂等窗口内使用相同键和相同请求体时，服务应返回同一个任务；相同键配不同请求体时返回 `REQUEST_1001`。

## 4. 状态机

```text
QUEUED → RUNNING → SUCCEEDED
                 ↘ FAILED
                 ↘ TIMED_OUT
QUEUED/RUNNING → CANCELLED
```

- `SUCCEEDED` 表示工具正常完成，允许 `findings` 非空。
- `FAILED` 表示环境、执行、分析器或产物访问发生系统错误。
- `TIMED_OUT` 必须携带 `EXEC_4002`。
- 终态不可回到 `QUEUED` 或 `RUNNING`。

## 5. 错误码

| 错误码 | 含义 | 默认可重试 |
|---|---|---|
| `REQUEST_1001` | 请求字段、枚举或幂等条件无效 | 否 |
| `BASELINE_2001` | 增量任务缺少基线 | 否 |
| `BASELINE_2002` | 基线 commit 与 `base_commit` 不匹配 | 否 |
| `BASELINE_2003` | 基线配置与当前配置不匹配 | 否 |
| `ENV_3001` | 指定环境不可用 | 视情况 |
| `ENV_3002` | 镜像或环境构建失败 | 视情况 |
| `EXEC_4001` | 构建或验证命令失败 | 否 |
| `EXEC_4002` | 任务执行超时 | 是 |
| `ANALYSIS_5001` | 检测器内部分析失败 | 是 |
| `ARTIFACT_6001` | 产物不存在、不可读或校验失败 | 是 |
| `REPAIR_7001` | REPAIR 收到非 MISSING finding | 否 |
| `REPAIR_7002` | 请求、报告或 finding 的 commit 不一致 | 否 |
| `REPAIR_7003` | 请求、报告或 finding 的 configuration 不一致 | 否 |
| `REPAIR_7004` | 报告引用、读取地址或实际内容不一致 | 否 |
| `INTERNAL_9001` | 未分类服务端错误 | 是 |

错误响应必须包含可读 `message` 和布尔值 `retryable`，不得把完整敏感日志放入消息；日志应作为 Artifact 返回。

## 6. 产物引用

最小字段：

```json
{
  "artifact_id": "actual-graph-full01",
  "type": "ACTUAL_GRAPH",
  "uri": "artifact://a06/full01/actual.json",
  "media_type": "application/json",
  "producer_job_id": "job-full01",
  "repository_commit": "1111111111111111111111111111111111111111",
  "configuration_id": "gcc-O0-linux-amd64"
}
```

`artifact://` 的解析或下载方法必须由 A06/B06 共同确认。使用 HTTP 下载时，可增加 `encoding` 与 `read_method`，明确匿名 HTTPS URL、预期状态和响应媒体类型；文本产物统一使用 UTF-8。无法读取或完整性不符时返回 `ARTIFACT_6001`。

## 7. Finding 语义

- `MISSING`：目标构建时实际需要某依赖，声明图遗漏该边。
- `REDUNDANT`：声明图存在依赖边，但当前提交和配置下的实际执行不需要它。
- 每条 finding 至少包含目标、依赖、提交、配置、检测器和一条证据。
- `INSTRUCTOR_ORACLE` 只能用于人工测试基线，不可计作工具自动检测结果。

## 8. 版本策略

- 当前 Schema 版本为 `1.0.0`。
- 新增可选字段为兼容变更；新增必填字段、删除字段、改名、改变枚举或语义为破坏性变更。
- 破坏性变更提升主版本号，并保留旧版本样例和迁移说明。
- A06 与 B06 必须在同一次接口变更中同步 Schema、OpenAPI、有效样例、无效样例和 ADR。

## 9. B06 确认状态

2026-09-23，A06 接受 B06 固定标签 `e2-contract-v1`（提交 `2dd66f81840c3ba3701967349b21fe85ceff713c`）作为 REPAIR 联调基线：

- 接受单一 `input.configuration` 和 finding 选择摘要结构；
- 接受 `REPAIR_7001` 至 `REPAIR_7004`；
- 已验证 GitHub Raw 可匿名读取；
- 接受 `MANUAL_REFERENCE` 和 `recheck: NOT_RUN` 对当前 E2 状态的诚实表达；
- A06 独立联网检查 22/22 通过，补丁应用与增量行为验证通过。

2026-09-26，A06 接受 B06 固定标签 `e2-draft-contract-v3`（提交 `f20ea569a43da1b23a0c93af8c943d2f0c02176c`）作为 DRAFT → BuildChecker 联调基线：

- Dockerfile 和日志通过匿名 GitHub Raw Artifact 交接；
- 镜像通过不可变 GHCR digest 交接；
- 请求和结果携带完整 configuration 与 argv 命令；
- A06 独立验证五份 Raw Artifact 及 GHCR manifest、config、六个 layer；
- DRAFT 输出到 FULL_CHECK 输入的字段转换固定在 ADR-0005 和互操作样例中。

Artifact 与镜像的服务级保存期限待约定；固定资源不可取得时必须显式失败，不能换用同名可变版本。
