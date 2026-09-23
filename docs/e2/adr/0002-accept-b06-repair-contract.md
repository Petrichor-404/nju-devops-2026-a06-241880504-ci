# ADR-0002：接受 B06 REPAIR 契约 v1

- 状态：Accepted
- 日期：2026-09-23
- 决策方：A06
- 对端基线：`smwy-cj/DevOps-Pro@e2-contract-v1`
- 对端提交：`2dd66f81840c3ba3701967349b21fe85ceff713c`

## Context

B06 基于 A06 的固定 MISSING 报告完成了 REPAIR 请求、人工参考成功结果、三类拒绝样例、Patch、Repair Report 和 Verification Log。A06 需要确认结构、错误码、匿名读取能力和固定联调版本。

评审还发现 A06 的 `common.schema.json` 将 finding 设置为 `additionalProperties: false`，但未声明 A06 报告已经使用的 `declaration_location`。这会造成自己的报告无法通过自己的公共类型定义，必须同步修正。

## Decision

1. 接受 B06 的单一 `input.configuration`；不再为 REPAIR 重复表达 environment 和 commands。
2. 接受请求内的 finding 选择摘要。ERROR_REPORT 仍是 detector 和 evidence 的权威来源，服务端必须下载报告并核对摘要。
3. 接受 `REPAIR_7001`（非 MISSING）、`REPAIR_7002`（commit 不匹配）、`REPAIR_7003`（configuration 不匹配）和 `REPAIR_7004`（报告引用或内容不一致）。
4. 接受 `e2-contract-v1` 为 E2 REPAIR 联调基线；所有读取使用固定标签，不使用可变分支 URL。
5. 接受成功样例的 `MANUAL_REFERENCE` 来源和 `recheck.status = NOT_RUN`。只有 MDFixer 和 BuildChecker 实际运行并提供任务及结果产物后，才能改为真实运行或 `PASSED`。
6. A06 公共 Schema 增加 configuration、read method、report reference、declaration location、REPAIR finding 和错误码定义。

## Verification

- 固定标签解引用到 `2dd66f81840c3ba3701967349b21fe85ceff713c`。
- 独立重跑 B06 校验：21/21 通过。
- A06 独立联网语义与完整性检查：22/22 通过。
- Patch SHA-256、字节数和内容与成功结果一致。
- Patch 可应用到 `f104b5bc7f4044a119d1b46aab5d64e70cf89de8`。
- 实际运行结果：初始输出 1；修改 `config.h` 后普通 `make` 重建并输出 2；clean build 输出 2。

## Consequences

- 后续 MDFixer 实现以该版本作为输入输出基线。
- 任何字段或错误码变化都需要新标签和 ADR，不得移动 `e2-contract-v1`。
- DRAFT 交接尚未因本 ADR 自动获得接受，需要单独评审。
- B06 后续宜在 `.gitattributes` 增加 `*.sh text eol=lf`，以便 Windows+WSL 直接重跑 shell 脚本；该建议不阻塞本次接受。
