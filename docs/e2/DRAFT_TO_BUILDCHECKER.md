# DRAFT → BuildChecker 环境交接提案

状态：已确认。A06 依据 [`adr/0005-accept-b06-draft-contract-v3.md`](adr/0005-accept-b06-draft-contract-v3.md) 接受 B06 `e2-draft-contract-v3` 作为 DRAFT → BuildChecker 联调基线；ADR-0004 保留为上一轮请求修改的历史记录。

## 1. A06 为什么需要 DRAFT

BuildChecker 必须在固定提交、固定构建配置和可运行环境中执行一次 clean build。若 B06 的 DRAFT 已为该项目准备好容器镜像，A06 可以直接引用这个环境，而不必自行猜测需要安装哪些编译工具和库。

## 2. 建议交接的信息

| B06 可能提供的信息 | A06 的使用位置 | 需要核对的事 |
| --- | --- | --- |
| 仓库 URL 和完整提交 SHA | `input.repository.url`、`input.repository.commit` | 与被检查的代码版本完全一致。 |
| 可运行镜像引用 | `input.runtime_environment.image` | 镜像能否取得、是否固定到不可变摘要；摘要可填 `image_digest`。 |
| OS、架构、编译器等工具版本 | `input.runtime_environment.os`、`architecture`、`tool_versions` | 与镜像中的真实工具一致。 |
| 构建配置编号 | `input.runtime_environment.configuration_id` | 能区分编译参数、环境和构建模式；图与报告沿用同一编号。 |
| DRAFT 的构建过程日志 | B06 的独立产物，供 A06 了解环境；当前 `FULL_CHECK` 请求没有接收它的字段 | A06 与 B06 都知道怎样读取，并能追查到 DRAFT 任务。 |
| clean、build、可选 verify 命令 | `input.build` | 命令由哪方提供或确认，需双方决定。 |

这里的字段路径是 A06 已定义的 `FULL_CHECK` 请求字段；左侧不是 B06 已确认的 DRAFT 输出 Schema。DRAFT 的日志与 `FULL_CHECK` 成功结果中可选的 `build_log` 分属不同任务，应各自记录 `producer_job_id`。A06 的有效请求样例暂用 `example.org/a06/build-env:1.0` 演示镜像引用，不表示该镜像真实存在。

## 3. 调用前的核对

调用方应核对镜像可读取、仓库提交准确、配置编号与镜像条件相符，并明确项目根目录和 clean/build 命令。环境不可用应表现为系统错误，例如 `ENV_3001`；clean/build 执行失败应表现为 `EXEC_4001`，不能写入 MD/RD 报告。产物引用应记录生产它的 Job、仓库提交和构建配置。

## 4. v3 已确认的决定

1. DRAFT 返回 GHCR digest 固定引用；A06 同时填写 `runtime_environment.image` 和 `image_digest`。
2. DRAFT 请求与成功输出都携带 clean/build/verify argv；A06 将其包装成 FULL_CHECK command 对象，工作目录 `.` 相对于 `repository.subdirectory`。
3. Dockerfile 和日志通过匿名 GitHub Raw HTTPS Artifact 读取，包含 UTF-8、SHA-256 和大小；镜像通过匿名 GHCR 拉取。
4. 无法取得固定镜像或 Artifact 时返回 `ENV_3001` 或 `ARTIFACT_6001`，不得退回可变标签。
5. DRAFT 输出同时绑定完整仓库提交和 `configuration_id`；A06 已核对固定提交与标签中的 Dockerfile、Makefile、源码构建输入一致。

具体转换结果见 `contracts/examples/interop/a06-b06/full-check-from-draft-v3.json`，锁定信息见 `contracts/baselines/b06-draft-e2-contract-v3.json`。
