# E2 BuildChecker 接口契约设计

## 目标与范围

A06 需要一份可审查的 `FULL_CHECK` 接口契约。调用方应能指定准确的仓库版本和构建条件，提交一次全量依赖检查，区分“检测正常完成”和“工具执行失败”，并读取依赖图与 MD/RD 报告。本阶段交付接口文件和样例；实际构建追踪、真实项目构建和 HTTP 服务部署不属于 E2 范围。

本设计以 `feat/common-contract` 分支的 `cf0fe7d` 提交为基础。E2 课件和 BuildChecker 论文给出方法依据：追踪一次清理旧结果后的完整构建，取得实际文件依赖；从 GNU Make 的内部数据库取得声明依赖；按构建目标比较项目内的两类依赖。论文方法用于确定接口需要哪些信息；本分支不宣称复现了论文的实验结果。

## 交付文件

- `contracts/schemas/full-check.schema.json`：定义 `FULL_CHECK` 的请求和 Job 响应，复用公共字段。
- `contracts/schemas/error-report.schema.json`：定义独立的错误报告，包括 BuildChecker 的检测发现与证据。
- `contracts/examples/full-check/`：提供有效请求、已受理 Job、成功 Job、失败 Job、无效请求、依赖图和报告样例，并用简短说明标明各样例的预期结果。
- `docs/BUILDCHECKER_CONTRACT.md`：解释字段含义、方法边界、成功与失败的区别、依赖图格式和完整例子。
- `docs/DRAFT_TO_BUILDCHECKER.md`：提出 DRAFT 到 BuildChecker 的交接方式，明确标出尚待 B06 确认的决定。

本部分不修改 `common.schema.json`、`openapi.yaml`、`scripts/validate.py`、其他成员负责的文件或个人贡献记录。将专项 Schema 接入公共 OpenAPI 和总校验脚本，是公共契约负责人后续的集成工作。

## 请求与环境交接

请求复用公共字段 `schema_version`、`trace_id`、`idempotency_key` 和 `job_type`。专项 Schema 要求 `job_type` 固定为 `FULL_CHECK`。`input` 必须包含：

- `repository`：仓库 URL、完整的 40 位提交 SHA，以及可选的项目根目录子路径。
- `runtime_environment`：`configuration_id`、操作系统、处理器架构和可使用的镜像引用。在 B06 确认输出前，镜像的不可变摘要仍为可选字段。
- `build`：明确的 `clean` 和 `build` 命令；命令参数数组与工作目录沿用公共定义。
- `execution_policy`：超时时间，以及可选的资源和网络限制。

DRAFT 交接文档先提出一种字段映射：把 B06 提供的容器镜像、构建日志、仓库提交和构建配置对应到上述请求字段。镜像引用的最终形式以及产物的读取协议仍待 B06 评审。接口测试可以先使用独立准备的镜像构造有效请求，不必等 B06 完成 DRAFT。

## Job 结果与产物

服务受理请求后返回状态为 `QUEUED` 的 Job，其 `job_id` 由服务端生成。成功的 Job 使用 `status: SUCCEEDED`；`output` 包含 `ACTUAL_GRAPH`、`DECLARED_GRAPH` 和 `ERROR_REPORT` 三类产物引用，以及 MISSING、REDUNDANT 发现数量；还可以附带 `BUILD_LOG` 引用。报告中没有发现依赖错误，也属于一次成功检查。

依赖图文件是 JSON 产物。每份图记录 Schema 版本、图的种类、仓库提交、构建配置编号、生产它的 Job 编号，以及“目标—依赖”关系数组。路径统一为相对于项目根目录的规范化路径。实际图记录构建执行期间观察到的依赖；声明图记录从 GNU Make 内部数据库得到的依赖。本分支通过文档和样例说明图格式；可复用的图 Schema 在与 EChecker 负责人集成时协商。

产物引用必须包含 `producer_job_id`、`repository_commit` 和 `configuration_id`。报告和依赖图的元数据应与请求及生产它们的 Job 一致。JSON Schema 可以检查字段是否存在、单份数据的结构是否正确；跨文件字段是否一致，需要在集成校验时另行检查，不能假称仅靠 JSON Schema 就能证明。

## 检测发现与执行失败

独立的错误报告记录被检查的提交、构建配置、生产它的 Job，以及一组检测发现。每条发现使用公共 `finding` 结构：检测器固定为 `BUILDCHECKER`，类型为 MISSING 或 REDUNDANT，并包含目标、依赖和至少一条证据。证据可以指向文件访问记录、Make 声明位置或相关产物。报告描述的是查出的依赖错误，不代表检测工具执行失败。

如果构建环境不可用、命令执行失败、追踪或分析失败，或者任务超时，Job 应使用 `FAILED` 或 `TIMED_OUT`，并返回公共格式的结构化 `error`。不完整的报告不能伪装为成功结果。专项 Schema 只要求状态为 `SUCCEEDED` 的 Job 提供成功结果。

只有项目内的依赖才进入 MD/RD 判断。按照 BuildChecker 论文的方法，项目外的系统头文件和库需要排除。这是检测语义，应在说明文档中写清；E2 的 Schema 无法验证将来追踪程序对文件的分类是否正确。

## 校验与验收

本分支的样例需要证明：

1. 有效请求被受理后，返回排队中的 Job。
2. 即使发现 MISSING，正常完成的 Job 仍为 `SUCCEEDED`，并提供三类必需的产物引用。
3. 构建失败表示为系统错误，而不是 MISSING 发现。
4. 错误的 `job_type` 或缺少完整提交 SHA 的请求被拒绝。
5. 依赖图和报告样例与成功 Job 指向同一提交、构建配置和生产任务。

使用支持 Draft 2020-12 的 JSON Schema 校验器检查 Schema 和样例。如果本地尚未安装校验器，本分支会写明可复现的安装依赖与校验命令，不会把未运行的检查说成已通过。文档和样例还需对照 E2 课件及 BuildChecker 论文。契约校验通过，不等于真实检测器的性能或正确性已经得到验证。

## 协作与提交作者

本分支与当前 `feat/common-contract` 检出目录隔离；原目录中尚未提交的 `.gitignore` 修改不会复制到这里。Git 提交使用实际配置的作者，不会记在未实际提交的其他成员名下。B06 的交接决定和 BuildChecker 负责人的个人贡献记录，需要相关成员自行审阅并完成。
