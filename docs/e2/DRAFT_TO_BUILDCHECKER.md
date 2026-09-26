# DRAFT → BuildChecker 环境交接提案

状态：A06 的 E2 提案。A06 已评审 B06 `e2-contract-v1` 中的 DRAFT 样例，但因公共 Job 格式、功能输出、镜像可取得性和环境字段存在阻塞问题，依据 [`adr/0004-request-changes-b06-draft-contract.md`](adr/0004-request-changes-b06-draft-contract.md) 请求修订，尚未接受为联调基线。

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

## 4. 与 B06 需要确认的决定

1. DRAFT 返回镜像名称、带 digest 的镜像引用，还是两者都返回？A06 当前要求 `image`，`image_digest` 可选。
2. 由哪方提供并确认 clean/build 命令？工作目录相对于哪个项目根目录？
3. DRAFT 的镜像、日志等产物是共享目录、对象存储还是 HTTP 下载？若使用 `artifact://`，双方怎样解析和读取？
4. 镜像和日志的保存期限、访问权限及无法取得时的错误行为是什么？
5. B06 如何证明镜像对应所声称的仓库提交和 `configuration_id`？

得到 B06 的真实样例后，双方应更新此提案、专项 Schema 与样例，并把决定记录到 ADR。当前不能据此声称双方已经联调成功。
