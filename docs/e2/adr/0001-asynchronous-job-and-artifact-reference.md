# ADR-0001：使用异步 Job 与 Artifact 引用

- 状态：Accepted by A06；Pending review by B06
- 日期：2026-09-20
- 决策者：A06

## Context

DRAFT 的环境生成、BuildChecker 的 clean build、EChecker 的增量分析和 MDFixer 的候选补丁验证都可能超过普通 HTTP 请求生命周期。依赖图、构建日志、镜像和 Patch 也可能较大。若客户端同步等待或在响应中传输全部内容，容易造成超时、重复执行和难以追踪的问题。

## Decision

采用版本化异步 Job：

- 创建端点受理请求后返回 HTTP 202、服务端生成的 `job_id` 和 `QUEUED`；
- 客户端通过 `GET /v1/jobs/{job_id}` 查询状态；
- 使用 `trace_id` 串联一次跨服务流程，使用 `idempotency_key` 防止重复创建；
- 小型摘要放在 `output`，大文件以 Artifact 引用传递；
- Artifact 绑定生产任务、源码提交和构建配置。

## Alternatives

### 同步 HTTP 请求

实现简单，但长时间构建容易超时，客户端断开后任务归属不清，并且无法自然表达排队、取消和进度查询。

### 直接共享本地文件路径

开发阶段方便，但跨主机或容器不可移植，路径权限和生命周期不明确。只允许在双方明确共享卷时作为 `artifact://` 的一种实现，不作为契约本身。

### 把日志和图直接嵌入响应

减少一次下载，但响应体不可控，轮询会重复传输大量内容，也不利于完整性校验。

## Consequences

- 服务需要保存 Job 状态和 Artifact 元数据。
- 双方需要实现或约定 `artifact://` 的解析方式。
- 消费方可在处理前校验 commit、`configuration_id` 和 SHA-256。
- API 多一次或多次轮询，但可以清楚区分分析发现和系统失败。

## Verification

- 有效创建请求返回 202 和 `QUEUED`。
- 终态 `SUCCEEDED` 有 `output`；`FAILED`、`TIMED_OUT` 有结构化 `error`。
- 删除增量基线、修改基线 commit 或配置时必须拒绝。
- 另一组能够根据 Artifact URI 获取文件，并核验生产任务及源码版本。
