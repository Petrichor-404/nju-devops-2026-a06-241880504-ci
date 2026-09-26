# INCREMENTAL_CHECK 契约样例

这里的 JSON 用于核对 E2 接口，不是 EChecker 实际运行后的实验结果。所有样例围绕同一个假设：一个项目从基线提交 C0 演进到当前提交 C1，`main.o` 的缺失声明 `config.h` 一直没修，而 C1 新增了一个同样漏声明的 `util.o`。

## 样例场景

两个提交都是 40 位完整 SHA 的占位值，仓库地址沿用 FULL_CHECK 样例的 `https://example.org/a06/sample.git`，构建配置为 `gcc-O0-linux-amd64`。

| | C0（基线 `1111…1111`） | C1（当前 `2222…2222`） |
| --- | --- | --- |
| `main.c` | 第 2 行 `#include "config.h"`，第 3 行 `#include "old.h"` | 保留 `config.h`，删除 `old.h` 的 include |
| `util.c` | 不存在 | 新增，第 2 行 `#include "util.h"` |
| `Makefile` 第 4 行 | `main.o: main.c unused.h` | 未变 |
| `Makefile` 第 8 行 | 不存在 | 新增 `util.o: util.c legacy.h` |
| 实际读取的文件 | `main.c`、`config.h`、`old.h` | `main.c`、`config.h`、`util.c`、`util.h` |

C1 只重建 `util.o` 并重新链接，`main.o` **没有重建**。这一点决定了下面的判断：`main.o` 相关结论沿用基线，`main.o -> old.h` 这条边的消失由源码 include 变化推导，而不是由“本次构建没有访问 `old.h`”推导。

### C0 的检测结果

| 实际图（3 条边） | 声明图（2 条边） | 结论 |
| --- | --- | --- |
| `main.o -> main.c` | `main.o -> main.c` | 无错误 |
| `main.o -> config.h` | — | MISSING `config.h` |
| `main.o -> old.h` | — | MISSING `old.h` |
| — | `main.o -> unused.h` | REDUNDANT `unused.h` |

### C1 的检测结果与变化

| 实际图（4 条边） | 声明图（4 条边） | 结论 | 相对 C0 |
| --- | --- | --- | --- |
| `main.o -> main.c` | `main.o -> main.c` | 无错误 | — |
| `main.o -> config.h` | — | MISSING `config.h` | 保持不变 |
| — | `main.o -> unused.h` | REDUNDANT `unused.h` | 保持不变 |
| `util.o -> util.c` | `util.o -> util.c` | 无错误 | — |
| `util.o -> util.h` | — | MISSING `util.h` | **新增** |
| — | `util.o -> legacy.h` | REDUNDANT `legacy.h` | **新增** |
| `main.o -> old.h`（C0 有，C1 无） | — | MISSING `old.h` | **消除** |

变化计数为 `added 2`、`removed 1`、`unchanged 2`；当前提交的两类发现为 `missing 2`、`redundant 2`。图更新为 `3 - 1 = 4 - 2 = 2` 条保留边。

## 样例及预期

| 文件 | 预期 | 检查点 |
| --- | --- | --- |
| `request-valid.json` | 有效 | 基线提交、当前提交、环境、增量构建命令和 `baseline` 两个 Artifact 引用齐备且一致。 |
| `request-invalid-missing-baseline.json` | 拒绝（`BASELINE_2001`） | 没有 `baseline`，JSON Schema 直接拒绝。 |
| `request-invalid-base-commit.json` | 拒绝（`REQUEST_1001`） | `base_commit` 写成短 SHA，Schema 直接拒绝。 |
| `request-invalid-job-type.json` | 拒绝（`REQUEST_1001`） | `job_type` 写成 `FULL_CHECK`，Schema 直接拒绝。 |
| `request-invalid-baseline-commit-mismatch.json` | 拒绝（`BASELINE_2002`） | `baseline.commit` 与 `base_commit` 不同。 |
| `request-invalid-baseline-report-commit.json` | 拒绝（`BASELINE_2002`） | 基线报告的 `repository_commit` 与 `base_commit` 不同。 |
| `request-invalid-baseline-configuration-mismatch.json` | 拒绝（`BASELINE_2003`） | 基线配置 `gcc-O2-linux-amd64` 与当前配置不同。 |
| `request-invalid-baseline-split-producer.json` | 拒绝（`BASELINE_2001`） | 图与报告来自两次不同的基线任务。 |
| `request-invalid-same-commit.json` | 拒绝（`REQUEST_1001`） | `base_commit` 与当前提交相同，没有增量。 |
| `job-queued.json` | 有效 | 服务已受理，任务处于 `QUEUED`。 |
| `job-succeeded.json` | 有效 | 虽然发现 MD/RD，任务仍为 `SUCCEEDED`，并引用更新后的图、当前报告和变化报告。 |
| `job-failed-baseline-mismatch.json` | 有效 | 基线配置不一致使用 `BASELINE_2003`，`output` 为空。 |
| `job-invalid-success-no-delta.json` | 拒绝 | 成功结果缺少变化报告引用。 |
| `job-invalid-failed-no-error.json` | 拒绝 | `FAILED` 任务缺少系统 `error`。 |
| `job-invalid-baseline-rejection-with-output.json` | 拒绝 | 基线被拒绝却带着一份成功结果，违反 ADR-0003“拒绝就是拒绝”。 |
| `baseline-actual-graph.json`、`baseline-declared-graph.json` | 元数据与边检查通过 | C0 的三条实际边与两条声明边。 |
| `current-actual-graph.json`、`current-declared-graph.json` | 元数据与边检查通过 | C1 的四条实际边与四条声明边。 |
| `baseline-error-report.json` | 有效 | C0 的两条 MISSING 和一条 REDUNDANT，各有证据。 |
| `current-error-report.json` | 有效 | C1 的两条 MISSING 和两条 REDUNDANT，`detector` 为 `ECHECKER`。 |
| `delta-report.json` | 有效 | 三段结构与三类变化齐全，边更新摘要与两张实际图的差集一致。 |
| `md-fixer-handoff.json` | 有效 | 只包含当前提交上的两条 MISSING 发现。 |
| `md-fixer-handoff-invalid-redundant.json` | 拒绝 | 把 REDUNDANT 发现放进了修复候选。 |
| `md-fixer-handoff-invalid-commit.json` | 拒绝 | 把已消除的 C0 发现放进了修复候选。 |

`md-fixer-handoff*.json` 不是新增的 Artifact 类型，而是 A06 用来演示并校验“只交接当前提交 MISSING 发现”这条规则的表现形式；它同时引用当前报告与变化报告，便于 B06 复核选择依据。

## 在 Windows PowerShell 中复现

在仓库根目录执行：

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r contracts/examples/incremental-check/requirements.txt
& .\.venv\Scripts\python.exe contracts/examples/incremental-check/validate_examples.py
```

校验器使用支持 Draft 2020-12 的 `jsonschema`，只从本仓库加载公共与专项 Schema，不从网络获取 Schema，也不需要联网。

## 校验器检查什么

1. 三个 Schema 本身合法，且跨文件 `$ref` 能解析；
2. 一个有效请求通过，三个无效请求被 Schema 拒绝，五个基线错误的请求被基线一致性规则按 `BASELINE_2001`、`BASELINE_2002`、`BASELINE_2003`、`REQUEST_1001` 逐一拒绝；
3. 三个有效 Job 通过，三个无效 Job 被拒绝，其中包括“基线被拒绝却输出结果”；
4. 变化报告通过专项 Schema，且上下文与请求中的 `baseline` 完全一致；
5. 两张报告里的发现**由两张实际图与两张声明图的差集重新推导得到**，而不是只检查字段是否存在；
6. `added`、`removed`、`unchanged` 恰好划分两份报告：新增等于当前减基线，消除等于基线减当前，保持不变等于两者交集，三类互不重叠；
7. 消除的发现保留 C0 提交与基线检测器，新增和保持不变的发现带当前提交；
8. 边更新摘要与基线图、当前图的差集一致，保留边数满足 `3 - 1 = 4 - 2 = 2`；
9. `finding_counts` 与报告内容一致，Job 的引用与计数与变化报告一致；
10. 每个 Artifact 引用都绑定生产任务、提交和配置，篡改配置后会被拒绝；
11. 修复候选只包含当前提交的 MISSING 发现，另两个反例分别因为含 REDUNDANT、含 C0 发现被拒绝；
12. 内存中篡改变化报告的分类后会被拒绝，证明第 6 条不是只会通过的断言。

当前 `32` 项检查全部通过。这是契约样例的校验结果，**不是** EChecker 已实现或论文效果已复现的证据。

## 本阶段边界

- 图文件没有独立 Schema。字段沿用 FULL_CHECK 已发布的图格式，并与 FULL_CHECK 负责人确认可以共享；正式共享 Schema 应在两个契约合并后接入项目级 `scripts/validate.py`。
- `ERROR_REPORT` 文档本身的 Schema 属于 FULL_CHECK 契约（当前尚未合并进 `main`）。本目录的报告样例按同一字段结构书写，校验器只核对本契约消费所需的信封字段、提交/配置绑定和证据完整性。
- 与 B06 的 MDFixer 交接样例是 A06 的提案，**尚未获得 B06 确认**；B06 的 REPAIR 契约只消费 `MISSING` 发现，双方对该选择的表述需要在评审中统一。
- E3 的真实 C0/C1/C2 样本（BACKLOG `E3-02`）将复用 `contracts/fixtures/missing-dependency/` 的构建方式，产生真实提交 SHA 与运行日志，替代本目录的占位 SHA。
