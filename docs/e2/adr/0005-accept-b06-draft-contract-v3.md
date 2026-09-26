# ADR-0005：接受 B06 DRAFT 契约 v3

- 状态：已接受
- 日期：2026-09-26
- 决策者：A06
- 固定标签：`e2-draft-contract-v3`
- 标签提交：`f20ea569a43da1b23a0c93af8c943d2f0c02176c`

## 背景

ADR-0004 对 B06 `e2-contract-v1` 中的 DRAFT 样例提出五项阻塞问题。B06 随后发布新的不可变标签 `e2-draft-contract-v3`，没有移动 `e2-contract-v1` 或 `e2-draft-contract-v2`。A06 对新标签进行了独立复评。

## 决定

A06 接受 `e2-draft-contract-v3` 作为 A06/B06 的 DRAFT → BuildChecker E2 联调基线。该决定不替换或改变 ADR-0002 已接受的 REPAIR 基线；两个接口分别锁定到各自标签。

五项原阻塞均已关闭：

1. DRAFT 请求、成功 Job 和失败 Job 使用公共 `1.0.0` 包络，并已纳入 Schema 与 Python/PowerShell 校验；
2. 固定源码、请求、成功结果、运行日志和构建验证均统一为 `hello DevOps`；
3. 镜像固定为匿名可取得的 GHCR digest；
4. 成功结果携带完整提交、configuration、OS、架构、工具版本和 argv 命令；
5. Dockerfile 与日志使用带 URL、UTF-8、SHA-256、大小和读取方法的 Artifact 引用。

## A06 独立验证

- 新鲜克隆标签后，Python 离线校验 `30/30`，PowerShell 离线校验 `30/30`；
- 五份 Raw Artifact 均匿名返回 HTTP 200，响应类型、字节数和 SHA-256 与结果声明一致；
- 通过匿名 GHCR Bearer token 读取并校验 manifest、config 和六个 layer，共 7 个 blob、`98,951,002` 字节；平台为 `linux/amd64`；
- 固定提交 `6e976ba21184aa77071fa1861054e850232c0f11` 中的 Dockerfile、Makefile 和源码与 v3 标签使用的构建输入 blob 完全相同；
- A06 主机未安装 Docker CLI/daemon，因此没有在本机启动容器。该限制不影响 Artifact 与镜像完整性结论；B06 提供的 GitHub Actions 运行 `36227553388` 记录了退出登录后按 digest 拉取和运行，输出 `hello DevOps`。

B06 的完整联网脚本在 A06 的 WSL 网络中为 `32/37`，五项失败均来自该 WSL 对 `raw.githubusercontent.com:443` 的连接拒绝。A06 随后通过主机 HTTP 客户端逐项读取同五个 URL，状态、媒体类型、哈希和大小全部通过，因此将其判定为评审环境网络差异，而不是契约缺陷。

完整锁定信息见 `contracts/baselines/b06-draft-e2-contract-v3.json`。

## DRAFT → FULL_CHECK 映射

- `output.image.reference` → `input.runtime_environment.image`
- `output.image.digest` → `input.runtime_environment.image_digest`
- `output.configuration` 中的配置标识、OS、架构和工具版本 → `input.runtime_environment` 对应字段
- `output.configuration.commands.clean/build/verify` 三个 argv 数组 → `input.build` 下三个 command 对象的 `argv`
- `input.repository` 原样进入 FULL_CHECK 请求

可执行样例见 `contracts/examples/interop/a06-b06/full-check-from-draft-v3.json`。

## 后果

- E2-09B 完成，A06 可以使用该不可变环境编写和验证 FULL_CHECK 请求。
- 镜像若未来被删除，应返回 `ENV_3001` 或 `ARTIFACT_6001`，不得悄悄改用同名可变标签。
- 后续版本必须发布新标签；不得移动 v3 或修改已经锁定的资源。
