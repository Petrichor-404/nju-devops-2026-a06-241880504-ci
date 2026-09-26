# ADR-0004：暂不接受 B06 DRAFT 契约并请求修订

- 状态：已决定
- 日期：2026-09-26
- 决策者：A06
- 评审对象：B06 `e2-contract-v1`，提交 `2dd66f81840c3ba3701967349b21fe85ceff713c`

## 背景

A06 的 BuildChecker 需要从 DRAFT 得到固定源码提交、可复现构建环境、clean/build/verify 命令和可读取日志。B06 的固定标签已经包含 DRAFT 请求、成功/失败结果、Dockerfile、日志和镜像 ID，因此 A06 对该部分进行了独立评审。REPAIR 契约已经通过 ADR-0002 接受，本 ADR 只讨论 DRAFT。

## 决定

A06 暂不把当前 DRAFT 样例作为 DRAFT → BuildChecker 联调基线，结论为 `CHANGES_REQUESTED`。B06 应发布新的不可变标签；不得移动或覆盖已经接受的 `e2-contract-v1`。

阻塞问题如下：

1. 三份 DRAFT JSON 没有遵循双方公共 Job 契约：版本是 `1.0` 而不是 `1.0.0`，标识符不符合公共格式，请求缺少 `idempotency_key`，结果缺少时间、输入回显等 Job 字段；失败码 `COMMAND_NOT_FOUND` 也不在公共错误模型内。B06 当前的 21 项校验没有覆盖这些 DRAFT 文件。
2. 固定源码和 `run-result.log` 都输出 `hello DevOps`，A06 在固定源码上重新执行 `make && ./hello` 也得到 `hello DevOps`；但请求的 `expected_output` 和成功结果的 `actual_output` 都写成 `hello E3`。
3. `draft-reference:latest` 是本地可变名称，`image-id.txt` 只是本地构建产生的 manifest-list ID，没有 registry、拉取方法或 OCI 归档，A06 无法取得并验证该镜像。
4. 成功结果没有携带源码提交、`configuration_id`、OS、架构、工具版本和结构化 clean/build/verify 命令，无法无歧义映射到 `FULL_CHECK.input.runtime_environment` 与 `FULL_CHECK.input.build`。
5. 日志只以相对路径字符串出现，没有 Artifact 的 URL、媒体类型、哈希、大小和读取方法；日志实际为 UTF-16LE/CRLF，但接口没有声明编码。

完整资源哈希、匿名 Raw 地址和检查结果见 `contracts/baselines/b06-draft-e2-contract-v1-review.json`。

## B06 修订后的最低验收条件

- 为 DRAFT 请求与 Job 结果增加 Schema，并纳入自动校验；公共字段与 `1.0.0` 契约一致。
- 在源码、请求、成功结果和运行日志中统一预期输出，并重新生成日志与镜像证据。
- 提供可匿名取得、固定到 digest 的镜像引用，或提供带完整性信息和加载方法的 OCI 归档 Artifact。
- 成功输出携带固定提交、配置标识、OS、架构、工具版本以及 argv 形式的 clean/build/verify 命令。
- Dockerfile、构建日志、运行日志均以可读取 Artifact 交接；明确编码、SHA-256、大小和读取方法。
- 新标签需要说明它替代的是 DRAFT 部分，不改变 `e2-contract-v1` 的 REPAIR 接受结论。

## 后果

- A06 可以继续使用 B06 的 REPAIR 基线，现有 22/22 联网回归不受影响。
- DRAFT → BuildChecker 暂不能宣称双方已联调或已经接受。
- B06 发布修订标签后，A06 将重新检查 Schema、匿名资源、镜像可取得性、构建、功能输出和 FULL_CHECK 字段映射。
