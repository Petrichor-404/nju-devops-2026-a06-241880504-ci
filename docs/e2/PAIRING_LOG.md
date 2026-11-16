# A06 / B06 配对组交接记录

## 2026-09-21：B06 请求 MISSING 报告样例

- B06 仓库：`https://github.com/smwy-cj/DevOps-Pro`
- B06 请求：一条包含被测仓库、完整 commit SHA、构建配置、target、dependency、Makefile 路径与位置、判断依据、报告 URI 和读取方法的 MISSING finding，用于编写 REPAIR 请求及成功/拒绝样例。
- A06 决定：提供真实可复现的人工基线；报告来源标记为 `INSTRUCTOR_ORACLE`。

### A06 交付

- Fixture commit：`f104b5bc7f4044a119d1b46aab5d64e70cf89de8`
- Finding：`main.o` 缺少 `config.h`
- 报告版本：`e2-missing-report-v2`
- 报告 URI：`https://gitee.com/yuisawe/nju-devops-2026-a06/raw/e2-missing-report-v2/contracts/examples/interop/a06-b06/missing-report.json`
- 读取方法：匿名 HTTPS GET；UTF-8 解码；虽然 HTTP 头为 `text/plain; charset=utf-8`，正文按 JSON 解析。
- 行为证据：修改 `config.h` 后增量构建仍输出 1；相同源码 clean build 输出 2。

### 待 B06 返回

1. REPAIR 请求样例及其 Schema；
2. 修复成功响应，包含 Patch、构建、功能验证和重检结果；
3. 至少三个拒绝样例：REDUNDANT finding、commit 不匹配、configuration 不匹配；
4. B06 是否接受上述 URI 和读取方法。

## 2026-09-23：A06 评审 B06 REPAIR 契约 v1

- B06 固定标签：`e2-contract-v1`
- 标签提交：`2dd66f81840c3ba3701967349b21fe85ceff713c`
- B06 声明校验：联网 `21/21 checks passed`
- A06 独立语义与产物校验：`22/22 checks passed`
- A06 独立补丁测试：`git apply --check`、构建、功能和增量行为全部通过

### A06 确认

1. 接受 B06 的 `input.configuration` 和 `input.finding` 结构；
2. 接受 `REPAIR_7001`、`REPAIR_7002`、`REPAIR_7003`，并接受契约内补充的 `REPAIR_7004`；
3. 已确认 Schema、请求、响应、Patch、Repair Report 和 Verification Log 均可匿名读取；
4. 同意以 `e2-contract-v1` 作为 A06/B06 的 E2 REPAIR 联调基线；
5. 接受成功样例使用 `MANUAL_REFERENCE`，并要求在 BuildChecker 未运行时保持 `recheck.status = NOT_RUN`。

### 非阻塞改进建议

B06 的 `.gitattributes` 已固定 Patch、Artifact JSON 和日志使用 LF，`*.sh` 的 LF 规则需补充。Windows 检出后 `scripts/verify-patch.sh` 可能变成 CRLF 并在 WSL 中失败。建议后续增加：

```gitattributes
*.sh text eol=lf
```

该问题不影响 Schema、样例、产物或固定标签的接受结论。

## 2026-09-26：A06 评审 B06 DRAFT 样例

- 评审标签：`e2-contract-v1`
- 标签提交：`2dd66f81840c3ba3701967349b21fe85ceff713c`
- DRAFT 固定源码提交：`3828e6e5e6f7ea27c25b0d627edef9e06b433152`
- 资源访问：请求、结果、Dockerfile、源码与日志的 GitHub Raw 地址均可匿名读取
- A06 本机构建：`make && ./hello` 成功，实际输出 `hello DevOps`
- 决定：`CHANGES_REQUESTED`，暂不接受当前 DRAFT 样例为 DRAFT → BuildChecker 基线

### 阻塞问题

1. DRAFT JSON 不符合公共 `1.0.0` Job Schema，且未被 B06 校验器覆盖；
2. 请求和成功结果写 `hello E3`，源码、运行日志和 A06 重建均为 `hello DevOps`；
3. 镜像只有本地 `latest` 名称和 image ID，缺少可拉取的固定引用；
4. 缺少 FULL_CHECK 所需的提交、配置、OS/架构、工具版本与结构化命令；
5. 日志缺少 Artifact 完整性和读取方法，实际 UTF-16LE 编码未声明。

完整结论见 ADR-0004 与 `contracts/baselines/b06-draft-e2-contract-v1-review.json`。REPAIR 的接受结论不变。

## 2026-09-26：A06 接受 B06 DRAFT v3

- 固定标签：`e2-draft-contract-v3`
- 标签提交：`f20ea569a43da1b23a0c93af8c943d2f0c02176c`
- 固定源码提交：`6e976ba21184aa77071fa1861054e850232c0f11`
- 固定镜像：`ghcr.io/smwy-cj/devops-pro/draft-reference@sha256:b2dbfef36913f7322287f155650cea3f064d2986d414700e916f87404402d2c7`
- 决定：`ACCEPTED`

### A06 复评结果

1. 新鲜克隆后的 Python 与 PowerShell 离线校验均为 30/30；
2. 五份 GitHub Raw Artifact 均为 HTTP 200，媒体类型、UTF-8、SHA-256 和大小一致；
3. 匿名取得并校验 GHCR manifest、config 与六层镜像，共 7 个 blob、98,951,002 字节；平台为 `linux/amd64`；
4. 请求、成功结果、失败结果均符合公共 `1.0.0` Job Schema；
5. 源码、请求、结果和日志统一为 `hello DevOps`；
6. configuration 和 argv 命令可确定性映射到 A06 FULL_CHECK，映射样例已纳入 A06 专项 Schema 校验。

B06 的 GitHub Actions 运行 `36227553388` 已记录匿名按 digest 拉取和运行。A06 对 Registry 全部 blob 的独立校验已经覆盖镜像可取得性与完整性。

完整结论见 ADR-0005 与 `contracts/baselines/b06-draft-e2-contract-v3.json`。ADR-0004 作为上一轮请求修改记录保留；REPAIR 基线继续使用 `e2-contract-v1`。

## 2026-11-12：E12 实际在线 API 联调

B06 经用户转交 e11e12-1 接口契约、请求 JSON 和仅用于转发 API 的公钥账号授权。A06 蔡利扬通过自己的云服务器跳板，向 B06 实际共享编排服务提交请求；仅替换新的幂等键，input 不变。

- job_id：`job-e161d049699a4a14b486612b6e3596e4`
- trace_id：`trace-a2c181b49f344853ae5dfbdd632f1ec0`
- 最终状态：`SUCCEEDED`，五阶段齐全。
- base：`5c7dbf494b603b4679f05019a82aa1ea6fac2d95`
- target：`8b5d274e0a3a81f3c33bb3358e20117265cb813a`
- 15 个阶段/关联文件的 URI、SHA256、响应头及字节数校验通过；补丁 accepted=true，最终 MD=0。
- 数据范围：B06 提供的受控集成样例。此记录不改变 E2 的版本基线，也不将本轮样例称作外部生产项目。
- B06 已经用户转交消息确认 E12 联调通过，并表示按本轮 job_id/trace_id 归档；A06 再次离线校验同轮 15 个产物文件，检测报告、补丁和复验结果均已保存。B06 表示收到归档确认后将关闭 API，实际关闭状态未另行观测。对接人姓名/学号未提供，不代填。

结果摘要及请求哈希见 `docs/students/241880538/e11-e12/B06_实际在线联调.json`。
