# EChecker → MDFixer 交接提案

状态：A06 的 E2 提案，**尚未与 B06 确认**。此文档只约定 A06 的 `INCREMENTAL_CHECK` 完成后交给 MDFixer 什么、对方必须核对什么；不把假设写成 B06 已实现的接口。B06 已接受的 REPAIR 基线见 `contracts/baselines/b06-repair-e2-contract-v1.json`，其拒绝码 `REPAIR_7001` 至 `REPAIR_7004` 仍以那份契约为准。

## 1. 为什么交接内容比 FULL_CHECK 更窄

BuildChecker 的报告描述“这个提交上有什么问题”，MDFixer 只需要修复其中的缺失依赖。EChecker 的报告除了当前发现，还包含**两次提交之间的变化**：某条发现是刚出现的、某条已经消失、某条一直存在。这三类里只有“当前提交上仍然成立”的错误值得修：

- `added` 的 MISSING：新引入的缺失声明，应该修。
- `unchanged` 的 MISSING：一直没修的缺失声明，应该修。
- `removed` 的发现：它只存在于基线提交，**在当前源码上修不了**，交出去会让 MDFixer 对着一份不存在的问题生成补丁。
- 任何 `REDUNDANT`：修复动作是删除声明，语义与“补缺失声明”相反，不属于 MDFixer 的职责。

因此交接规则是：**只能包含当前提交上的 MISSING 发现**，其余一律不进入修复候选。

## 2. 建议交接的内容

| A06 提供 | 用途 |
| --- | --- |
| 当前提交的 `ERROR_REPORT` Artifact 引用 | 权威发现来源。MDFixer 必须下载后自行筛选，不能只采信下面的选择摘要。 |
| `DELTA_REPORT` Artifact 引用 | 说明哪些发现是新增、消除或保持不变，供 MDFixer 判断修复范围变化。 |
| 当前提交 SHA 与 `configuration_id` | 与 B06 的 REPAIR 请求、补丁和重检结果对齐；三者必须完全一致。 |
| 选择摘要（`md-fixer-handoff.json` 形式的 `findings`） | 便于对方核对选择结果；它**不是**权威来源。 |
| `job_id` 与 `trace_id` | 追查这次增量检测的生产任务。 |

样例见 `contracts/examples/incremental-check/md-fixer-handoff.json`：它只包含 `finding-config-missing` 与 `finding-util-h-missing` 两条当前提交上的 MISSING 发现，并同时引用当前报告和变化报告。两个反例 `md-fixer-handoff-invalid-redundant.json`（混入 REDUNDANT）和 `md-fixer-handoff-invalid-commit.json`（混入已消除的 C0 发现）由样例校验器拒绝。

发现里保留 `declaration_location`（Makefile 路径与行号、当前文本）和证据，使 MDFixer 不必重新定位问题；这与 B06 已接受的 REPAIR 请求结构一致。

## 3. 双方需要核对的假设

1. **选择摘要与报告一致。** 摘要中的每条发现都应能在当前 `ERROR_REPORT` 中找到同 `finding_id`、同类型、同提交的记录；不一致时以报告为准，并按 B06 契约的 `REPAIR_7004` 处理。
2. **只接受 MISSING。** 收到 `REDUNDANT` 或基线提交的发现时应拒绝，对应 B06 的 `REPAIR_7001` 或 `REPAIR_7002`。A06 侧的样例校验器也执行同样的筛选，双方在各自入口各拦一次。
3. **提交必须一致。** 交接的提交是当前提交 C1；补丁和重检结果必须落回 C1，不能落在基线 C0 上。
4. **“消除”不等于“已修复”。** `removed` 只说明该错误在当前提交不再成立（本次样例中是因为删除了 `#include`），不代表有人修过声明。B06 在报告中不应把它计为修复成果。
5. **重检语义。** A06 期望修复后的重检是重新执行一次检测任务并返回新结果；在 EChecker 或 BuildChecker 尚未运行时，双方只能标记为未运行，沿用 B06 已接受的 `recheck.status = NOT_RUN` 表示方式。

## 4. 与 B06 需要确认的决定

1. 修复候选是走 A06 主动推送（Artifact URI），还是由 B06 在 REPAIR 请求里按 URI 拉取？
2. A06 的选择摘要是否保留，还是只提供当前报告与变化报告的引用？
3. REDUNDANT 发现是否需要单独交接给别的服务处理？当前 A06 不把它交给 MDFixer。
4. 增量任务的分批策略：B06 希望一次拿到全部当前 MISSING 发现，还是按目标分批？
5. 双方对“当前提交”的定义是否都以 40 位完整 SHA 为准（与公共契约第 2 条一致）？

得到 B06 的确认或真实样例后，双方应更新本提案、`DELTA_REPORT` 样例与 ADR，并把决定写入 `docs/e2/PAIRING_LOG.md`。当前不能据此声称双方已经完成 MDFixer 联调。
