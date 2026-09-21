# E2 BuildChecker 接口契约实施计划

> **供执行者使用：**必须按任务逐项执行，并使用 `superpowers:subagent-driven-development` 或 `superpowers:executing-plans`。每项任务以复选框跟踪。

**目标：**交付可校验的 `FULL_CHECK` 请求、Job 响应、错误报告及交接样例，使 A06 和 B06 能就 BuildChecker 的 E2 输入输出进行评审。

**结构：**专项 JSON Schema 通过 `$ref` 复用公共 Schema。有效和无效 JSON 样例位于同一目录，由独立的 Python 校验器验证。说明文档解释论文方法与接口字段之间的关系，并标出尚待 B06 确认的交接决定。

**技术：**JSON Schema Draft 2020-12、Python 3.12、`jsonschema>=4.22,<5`、Markdown。

**设计依据：**`docs/superpowers/specs/2026-09-21-e2-buildchecker-contract-design.md`

## 全局约束

- 从 `cf0fe7d` 的公共契约出发，仅在 `feat/full-check-contract` worktree 工作。
- `schema_version` 固定为 `1.0.0`；Git 提交使用 40 位小写 SHA；`job_type` 固定为 `FULL_CHECK`。
- 请求必须包含仓库、可运行镜像、构建配置、clean/build 命令和执行超时。
- `SUCCEEDED` 可含 MD/RD；工具执行失败写入 `error`，不能伪装成发现。
- 三类必需产物为 `ACTUAL_GRAPH`、`DECLARED_GRAPH`、`ERROR_REPORT`；每个产物引用须带生产任务、提交和配置。
- 不修改 `common.schema.json`、`openapi.yaml`、`scripts/validate.py`、其他成员的专项文件或个人贡献记录。
- 仅使用实际配置的 Git 作者；不得改写他人的作者信息。所有技术判断须区分“样例校验通过”与“真实检测器已实现”。

## 文件职责

| 文件 | 职责 |
| --- | --- |
| `contracts/schemas/full-check.schema.json` | 约束请求、任务输入、成功输出和 Job 状态下的输出。 |
| `contracts/schemas/error-report.schema.json` | 约束 BuildChecker 错误报告与每条 finding。 |
| `contracts/examples/full-check/requirements.txt` | 声明样例校验依赖。 |
| `contracts/examples/full-check/validate_examples.py` | 离线加载本地 Schema、验证有效/无效样例及跨文件字段一致性。 |
| `contracts/examples/full-check/*.json` | 完整的请求、Job、图和报告样例。 |
| `contracts/examples/full-check/README.md` | 列明各样例的预期结果和复现命令。 |
| `docs/BUILDCHECKER_CONTRACT.md` | 解释方法边界、字段、依赖图格式、MD/RD 与系统错误。 |
| `docs/DRAFT_TO_BUILDCHECKER.md` | 给 B06 的环境交接提案和未决事项。 |

## 评审重点

1. 检查 `job_type: REPAIR` 能否被拒绝，避免公共枚举把错误类型放行。
2. 检查缺少完整提交 SHA 或可运行镜像的请求能否被拒绝。
3. 检查含 MISSING 的 `SUCCEEDED` Job 是否仍被接受，而缺少三类产物之一是否被拒绝。
4. 检查失败 Job 是否必须携带系统 `error`，且不能被样例解释为检测发现。
5. 检查图、报告与产物引用的提交、配置和生产 Job 是否一致；单份 Schema 无法替代跨文件检查。

---

### Task 1: 请求契约和首批样例

**文件：**创建 `full-check.schema.json`、`requirements.txt`、`validate_examples.py`、`request-valid.json`、`request-invalid-job-type.json`、`request-invalid-commit.json`、`request-invalid-image.json`。

**接口：**使用公共 `#/$defs/requestBase`、`repository`、`runtimeEnvironment`、`buildSpec`、`executionPolicy`；产出 `#/$defs/request` 与 `#/$defs/input`，供后续 Job 样例复用。

- [ ] **步骤 1：先写校验器的请求样例清单。** 在 `validate_examples.py` 中定义预期表：

  ```python
  CASES = [
      ("request", "request-valid.json", True),
      ("request", "request-invalid-job-type.json", False),
      ("request", "request-invalid-commit.json", False),
      ("request", "request-invalid-image.json", False),
  ]
  ```

  校验器用 `Draft202012Validator.check_schema` 检查专项 Schema；用 `Registry().with_resources(...)` 按 `$id` 注册本地公共与专项 Schema，禁止自动访问网络。实例验证启用 `FormatChecker()`。把实际有效性与表中期望逐项比较，失败时退出非零并打印文件名及首个错误。

- [ ] **步骤 2：添加依赖并运行红灯。** `requirements.txt` 写 `jsonschema>=4.22,<5`。在 worktree 内用以下命令创建环境并运行；此时专项 Schema 尚不存在，预期命令失败并指出缺失 Schema：

  ```powershell
  & 'C:\Users\duoma\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m venv .venv
  & .\.venv\Scripts\python.exe -m pip install -r contracts/examples/full-check/requirements.txt
  & .\.venv\Scripts\python.exe contracts/examples/full-check/validate_examples.py
  ```

- [ ] **步骤 3：写请求 Schema 和四份样例。** Schema 的 `$id` 沿用公共文件的 Gitee raw/main 命名方式，根部 `$ref` 指向 `#/$defs/request`。使用 `allOf` 叠加公共 `requestBase` 与 `job_type: {"const":"FULL_CHECK"}`、专项 `input`。专项 `input` 要求 `repository`、`runtime_environment`、`build`、`execution_policy`，并设 `additionalProperties: false`；`runtime_environment` 在公共定义外额外要求 `image`。有效请求使用同一个 40 位小写提交；三个无效请求各只破坏一处：错误任务类型、缺少提交、缺少镜像。

- [ ] **步骤 4：运行绿灯并提交。**

  ```powershell
  & .\.venv\Scripts\python.exe contracts/examples/full-check/validate_examples.py
  git diff --check
  ```

  预期：四份请求样例的实际有效性与预期一致；提交信息为 `feat: define BuildChecker full-check request contract`，仅暂存本任务文件。

### Task 2: Job 响应与图产物样例

**文件：**扩展 `full-check.schema.json` 和 `validate_examples.py`；创建 `job-queued.json`、`job-succeeded.json`、`job-failed.json`、`job-invalid-success-output.json`、`job-invalid-failed-no-error.json`、`actual-graph.json`、`declared-graph.json`。

**接口：**产出 `#/$defs/job` 与 `#/$defs/output`；三类必需产物引用复用公共 `artifactRef`，额外要求 `configuration_id` 并固定各自的 `type`。

- [ ] **步骤 1：先给校验器添加 Job 样例预期。**

  ```python
  CASES += [
      ("job", "job-queued.json", True),
      ("job", "job-succeeded.json", True),
      ("job", "job-failed.json", True),
      ("job", "job-invalid-success-output.json", False),
      ("job", "job-invalid-failed-no-error.json", False),
  ]
  ```

  另检查两份图的 `schema_version`、`graph_kind`、`repository_commit`、`configuration_id`、`producer_job_id`、`edges`，并与成功 Job 的三类引用核对。

- [ ] **步骤 2：运行红灯。**

  ```powershell
  & .\.venv\Scripts\python.exe contracts/examples/full-check/validate_examples.py
  ```

  预期：缺少 Job 定义或样例导致非零退出。

- [ ] **步骤 3：实现响应约束和样例。** `job` 通过 `allOf` 复用公共 `jobEnvelope`，固定 `job_type`，并要求 `input` 符合专项定义；当 `status=SUCCEEDED` 时，`output` 须符合专项 `output`。后者必须有 `actual_graph`、`declared_graph`、`error_report` 和 `finding_counts`；两个计数是非负整数；`build_log` 可选。构造 `QUEUED`、含一个 MISSING 与一个 REDUNDANT 的 `SUCCEEDED`、含 `EXEC_4001` 的 `FAILED`、缺一类必需产物的无效成功 Job，以及缺少系统 `error` 的无效失败 Job。两份图使用相对路径，实际图包含 `main.o -> config.h`，声明图包含 `main.o -> unused.h`。

- [ ] **步骤 4：运行绿灯并提交。** 运行任务 1 的校验命令，预期请求与 Job 样例全部符合有效性预期；运行 `git diff --check`。提交信息为 `feat: add full-check job and graph examples`，仅暂存本任务文件。

### Task 3: 错误报告与跨文件一致性

**文件：**创建 `error-report.schema.json`、`error-report.json`、`error-report-invalid-detector.json`；扩展 `validate_examples.py`。

**接口：**报告根字段为 `schema_version`、`producer_job_id`、`repository_commit`、`configuration_id`、`findings`。每条 finding 复用公共 `finding`，但 `detector` 固定为 `BUILDCHECKER`。

- [ ] **步骤 1：先添加报告样例预期与跨文件断言。**

  ```python
  CASES += [
      ("report", "error-report.json", True),
      ("report", "error-report-invalid-detector.json", False),
  ]
  ```

  校验器还需检查成功 Job 的每个产物引用以及两份图、报告，都与 Job 的 `job_id`、`input.repository.commit`、`input.runtime_environment.configuration_id` 一致；报告的 MISSING/RD 数量必须等于 `finding_counts`。为证明这项核对不是只检查正常样例，在内存中复制成功 Job，把一个产物引用的 `repository_commit` 改成另一个 40 位 SHA，断言跨文件核对函数拒绝这个副本，不修改磁盘上的有效样例。

- [ ] **步骤 2：运行红灯。** 运行同一校验命令，预期因报告 Schema 或样例缺失而失败。

- [ ] **步骤 3：实现报告 Schema 与两份报告。** 根对象禁止额外字段；有效报告包含对 `config.h` 的 MISSING 和对 `unused.h` 的 REDUNDANT，分别提供 `FILE_ACCESS`、`MAKE_DECLARATION` 证据；无效报告仅把一条 finding 的 detector 改为 `ECHECKER`。验证器不得把无效报告的拒绝误判为脚本失败。

- [ ] **步骤 4：运行绿灯并提交。** 运行校验命令和 `git diff --check`，预期全部预期有效样例通过、预期无效样例被拒绝，跨文件核对通过。提交信息为 `feat: define BuildChecker error report contract`，仅暂存本任务文件。

### Task 4: 说明文档、交接提案和最终核对

**文件：**创建 `contracts/examples/full-check/README.md`、`docs/BUILDCHECKER_CONTRACT.md`、`docs/DRAFT_TO_BUILDCHECKER.md`。

**接口：**文档引用任务 1—3 的具体 JSON 文件名，不新增另一套字段名。

- [ ] **步骤 1：先列文档验收清单。** `README.md` 列出每个 JSON 的有效性预期、安装与运行命令；BuildChecker 文档说明输入、输出、图的边格式、项目外依赖过滤、MD/RD 与系统失败区别；交接文档给出 DRAFT 镜像与日志到 `runtime_environment` 的字段映射，并明确镜像引用格式及 `artifact://` 读取方式仍待 B06 确认。

- [ ] **步骤 2：写文档并运行最终验证。**

  ```powershell
  & .\.venv\Scripts\python.exe contracts/examples/full-check/validate_examples.py
  git diff --check
  git status --short
  ```

  预期：样例校验全部通过；无空白错误；状态中只出现本任务文档。对照 E2 课件第 9、21、24、25 页及 BuildChecker 论文第 4 节，确认没有把论文的检测效果写成本组实验结果。

- [ ] **步骤 3：提交并做整分支审查。** 文档提交信息为 `docs: explain BuildChecker contract and DRAFT handoff`。随后审查从 `cf0fe7d` 到 HEAD 的全部改动，重点检查本计划“评审重点”的五类输入与失败情形。只报告实际执行过的验证结果。
