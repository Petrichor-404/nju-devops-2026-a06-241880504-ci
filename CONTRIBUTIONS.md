# 个人贡献记录

本文件只记录真实完成并已提交的工作。禁止代替其他成员创建提交或修改提交作者。

## 提交记录

| 成员 | 分支 | 提交 SHA | 工作内容 | 关联文件 | 验证结果 |
|---|---|---|---|---|---|
| 蔡利扬 | `main` | `0569ad4945ba87be61ccddd4ffeaf3e06a428659` | 初始化长期项目结构和协作规则 | README、TEAM_TASKS、BACKLOG、AI_USAGE | `git diff --cached --check`，推送成功 |
| 蔡利扬 | `feat/common-contract` | `cf0fe7d7374bd00974794396c11a9972303d3b03` | 定义公共异步 Job、Artifact 和 ADR | common.schema.json、INTERFACE_CONTRACT、ADR-0001 | JSON 解析、本地引用和正则检查通过 |
| 蔡利扬 | `feat/common-contract` | `f104b5bc7f4044a119d1b46aab5d64e70cf89de8` | 创建可复现的缺失依赖交接样本 | fixture、verify.sh、验证日志 | Ubuntu 22.04、GNU Make 4.3、GCC 11.4.0；增量输出 1、clean 输出 2 |
| 蔡利扬 | `feat/common-contract` | `73c6a6f0a0f8c70c0e44d7fef5529514f8ff3eb4` | 发布 A06 → B06 MISSING 报告 v1 | missing-report.json、交接 README | JSON 结构和跨字段检查通过 |
| 蔡利扬 | `feat/common-contract` | `34683cbf8ef126d2ce299aac4137b5613564e86c` | 按实际 Gitee Raw 响应修正读取契约并发布 v2 | missing-report.json、交接 README | HTTPS 200；正文可解析 JSON；公开证据含 PASS |
| 蔡利扬 | `feat/common-contract` | `0375381397d0998e0a6999bee02991aa91de10e6` | 独立评审并接受 B06 REPAIR 契约基线 | common Schema、固定基线清单、ADR-0002、联网验证脚本 | B06 校验 21/21；A06 校验 22/22；补丁应用和增量行为通过 |
| 王胜晟 | `feat/full-check-contract` | 待填写 | BuildChecker 与 FULL_CHECK | 待提交 | 待验证 |
| 王自宽 | `feat/incremental-contract` | 待填写 | EChecker 与 INCREMENTAL_CHECK | 待提交 | 待验证 |

## 合并请求记录

| 合并请求 | 作者 | 审核者 | 校验命令与结果 | 合并提交 |
|---|---|---|---|---|
| 待填写 |  |  |  |  |

## 填写规则

1. 使用 `git rev-parse HEAD` 获取完整提交 SHA。
2. “工作内容”描述设计或实现结果，不写“完成任务”等空泛文字。
3. “验证结果”必须包含实际执行的命令和结果摘要。
4. 团队讨论形成的共同决定写入 ADR；各自实现仍按提交作者记录。
