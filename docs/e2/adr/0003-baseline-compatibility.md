# ADR-0003：增量检测的基线兼容性与拒绝策略

- 状态：Accepted by A06；Pending review by B06
- 日期：2026-09-25
- 决策方：A06（EChecker 负责人王自宽）
- 编号说明：`TEAM_TASKS.md` 计划把本 ADR 写为 `docs/adr/0002-baseline-compatibility.md`。`0002` 编号与 `docs/e2/adr/` 路径已被 `0002-accept-b06-repair-contract` 占用，为避免重复编号，本决策编号为 `0003` 并沿用现有 `docs/e2/adr/` 目录。
- 相关文档：[`../ECHECKER_CONTRACT.md`](../ECHECKER_CONTRACT.md)、[`../INTERFACE_CONTRACT.md`](../INTERFACE_CONTRACT.md)

## Context

EChecker 与 BuildChecker 的关键差别是：它以上一提交的实际依赖图作为基线，只更新发生变化的部分，而不是重新做一次 clean build。这带来三个课程约束下的现实问题。

1. **不同构建配置的图不可比较。** `INTERFACE_CONTRACT.md` 第 2 条要求检测结果绑定 `repository_commit` 和 `configuration_id`。在 `gcc -O0` 下追踪到的实际依赖，与 `gcc -O2` 或另一套编译参数下的结果可能完全不同；用错配置的基线做差集，会把配置差异写成依赖变化。
2. **基线必须来自确定的提交。** 增量构建是否重建某个目标，取决于基线的构建状态。如果基线图来自另一个提交，那么“本次没有重建”不能推导为“这条依赖消失了”，新增、消除的结论都不成立。
3. **基线可能缺失或不可读。** 首次检测、基线产物过期、产物地址失效都会导致基线不可用。

EChecker 论文的增量思路只有在基线可信时才有意义。若在基线不匹配时“尽力而为”地继续，最危险的失败不是报错，而是**静默的假结果**：把上一次真实存在的 MISSING 报告成已消除。

## Decision

1. **基线是必填输入。** `INCREMENTAL_CHECK` 请求的 `input.baseline` 必须同时提供上一提交的实际依赖图（`ACTUAL_GRAPH`）和上一提交的检测报告（`ERROR_REPORT`），两者都用公共 Artifact 引用表达，必须带 `producer_job_id`、`repository_commit` 和 `configuration_id`。缺少 `baseline` 或缺少任一引用按 `BASELINE_2001` 拒绝。
2. **必须核对四项一致性，任何一项不符即拒绝：**
   - `input.baseline.commit` 等于 `input.base_commit`；
   - `input.baseline.actual_graph.repository_commit` 等于 `input.base_commit`；
   - `input.baseline.error_report.repository_commit` 等于 `input.base_commit`；
   - `input.baseline.configuration_id`、两个 Artifact 引用的 `configuration_id` 都等于 `input.runtime_environment.configuration_id`。
   提交不一致使用 `BASELINE_2002`；配置不一致使用 `BASELINE_2003`；Artifact 引用与实际内容不符使用 `ARTIFACT_6001`。
3. **拒绝就是拒绝。** 基线校验失败时任务进入 `FAILED`，只返回上述结构化 `error`，不得执行 clean build 后退化为一次全量检测并把它写成增量结果，也不得省略“消除”的发现继续输出变化报告。降级运行会使 `DELTA_REPORT` 的语义无法被下游信任；需要全量结果时应由调用方另外创建 `FULL_CHECK` 任务。
4. **基线与当前提交必须不同。** `input.base_commit` 等于 `input.repository.commit` 时没有增量，按 `REQUEST_1001` 拒绝。
5. **同一基线任务的图与报告应同源。** 两个引用的 `producer_job_id` 应指向同一次基线检测任务，以便下游追查基线是在哪次运行、哪个配置下产生的；不同源时按 `BASELINE_2001` 拒绝（视为基线不可用）。
6. **图的权威来源不变。** EChecker 输出当前提交的实际图与发现，但基线图、基线报告的 detector 语义仍由产生它们的任务决定；EChecker 不重写基线报告。

## Alternatives

### 基线不匹配时自动改为全量检测

实现简单，运行时不会因为没有基线而失败。但同一端点会给出两种不同来源的结果：调用方无法仅凭 `DELTA_REPORT` 判断“消除的发现”是真的消失，还是因为换了基线。这直接破坏 E2 “新增、消除、保持不变可区分”的验收目标。

### 只校验提交，不校验配置

可以省掉 `configuration_id` 的比较。但同一提交在不同编译参数下的实际依赖可能不同，缺配置校验会让配置差异污染依赖变化，`BASELINE_2003` 也就失去意义。

### 基线只要求实际图，不要求检测报告

基线图足以更新依赖图，但**不足以计算发现的变化**：要说明某条 MISSING 被消除，必须知道基线报告里是否存在它。仅凭基线图重新推导基线发现需要基线声明图，等于把基线报告的职责搬到 EChecker 里重复实现，并可能与 BuildChecker 的结论不一致。因此本决策要求基线报告一并传入，让“变化”的基准是当时实际发布的结论。

### 允许调用方不传基线，由服务端自行查找

省一步调用方的工作，但服务端必须猜测“哪个提交、哪个配置”才是正确的基线，把不确定性从显式输入搬到隐式推断，无法在请求校验阶段拒绝。

## Consequences

- `INCREMENTAL_CHECK` 的请求体积和前置条件高于 `FULL_CHECK`：调用方必须先有一次基线检测，且要保存基线图和报告。
- 三种基线错误码（`BASELINE_2001`、`BASELINE_2002`、`BASELINE_2003`）在 `common.schema.json` 中已存在，本决策只规定它们各自对应的校验条件，不新增错误码。
- 基线一致性是**跨字段、跨文件**的检查，JSON Schema 只能校验单个字段的形状；因此随 Schema 提供样例校验器，对基线一致性、变化报告分区和图更新做额外核对。
- 若将来允许“基线缺报告时仅输出当前发现、不输出变化”这种模式，属于语义变更，需要新版本号和新样例，不能沿用本契约的 `DELTA_REPORT` 含义。

## Verification

- `contracts/examples/incremental-check/` 中一个有效请求和七个无效请求分别被样例校验器接受或拒绝，覆盖：缺 `baseline`、`base_commit` 与 `baseline.commit` 不一致、基线报告提交不一致、基线配置不一致、基线与当前提交相同、`base_commit` 不是完整 SHA、`job_type` 写成别的类型。
- 校验器对基线四项一致性做真实断言，并用一次内存中篡改的配置验证该断言确实会拒绝，而不是只会通过。
- 变化报告的分区一致性（新增与基线不重叠、消除不在当前发现中、保持不变等于两者交集）由校验器核对。
