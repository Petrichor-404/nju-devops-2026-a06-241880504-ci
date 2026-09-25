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
| 王自宽 | `feat/incremental-contract` | `159e2ccf93371ef1bb3cf1112b42745c2e8f44ff` | 提炼并写定 EChecker 的 `INCREMENTAL_CHECK` 契约：基线两个产物、四项一致性核对、拒绝而非降级 | `docs/e2/ECHECKER_CONTRACT.md`、`docs/e2/adr/0003-baseline-compatibility.md` | 见文末分支验证：样例校验覆盖本契约的拒绝规则 |
| 王自宽 | 同上 | `d5758acbd36cf4d01c2c813cfeebfb5e81d3cddf` | 定义增量请求与 Job、变化报告两类 Schema，含“拒绝的基线不得带输出”约束 | `contracts/schemas/incremental-check.schema.json`、`contracts/schemas/delta-report.schema.json` | 三个 Schema 通过 `check_schema`，跨文件 `$ref` 可解析 |
| 王自宽 | 同上 | `7ee8d39e389a898a685e43c3dc30235d4440c90e` | 建立 C0→C1 样例集与校验器：有效/无效请求、Job 终态、图、报告、变化报告、修复候选 | `contracts/examples/incremental-check/`（28 个文件） | `python contracts/examples/incremental-check/validate_examples.py` 输出 32 项 PASS |
| 王自宽 | 同上 | `466bb29999d337e1b7c03d366a1ceaa12fa72238` | 写定 EChecker → MDFixer 交接提案与五个待确认决定 | `docs/e2/ECHECKER_TO_MDFIXER.md` | 对照 B06 已接受基线的 REPAIR 请求字段；标记为未获 B06 确认 |

### 王自宽分支验证（`feat/incremental-contract`）

- 提交作者：`petrichor <3065949840@qq.com>`；本机操作者确认该 Git 作者对应王自宽。分支从 `359aaee` 的 `main` 建立，未改写他人提交或署名。
- 分支校验命令：`python contracts/examples/incremental-check/validate_examples.py`，输出 `32 checks passed`。
- 校验内容：三个 Schema 合法且跨文件 `$ref` 可解析；一个有效请求通过，三个请求被 Schema 拒绝，五个请求被基线一致性规则按 `BASELINE_2001`、`BASELINE_2002`、`BASELINE_2003`、`REQUEST_1001` 拒绝；三个有效 Job 通过、三个无效 Job 被拒绝；两份报告中的发现由实际图与声明图的差集**重新推导**得到；新增、消除、保持不变三类恰好划分两份报告；消除的发现保留 C0 提交与基线检测器；图更新摘要与两张图的差集一致（`3 - 1 = 4 - 2 = 2` 条保留边）；修复候选只含当前提交的 MISSING 发现，两个反例分别因含 REDUNDANT、含 C0 发现被拒绝；篡改配置的产物引用和篡改分类的变化报告都会被拒绝。
- 上述校验是**契约样例**校验，不证明 EChecker 检测器已实现、增量图更新算法正确或论文效果已复现，也不表示 B06 已确认 MDFixer 交接。
- 与 `feat/full-check-contract` 的关系：本分支基于 `main`，未包含该分支的 `error-report.schema.json`；`ERROR_REPORT` 文档格式仍以 FULL_CHECK 契约为准。两个分支合并后需要确认共享图格式，并把专项校验接入项目级 `scripts/validate.py`（`E2-08`）。

## 合并请求记录

| 合并请求 | 作者 | 审核者 | 校验命令与结果 | 合并提交 |
|---|---|---|---|---|
| 分支已推送，合并请求待创建 | 王自宽 | 蔡利扬（待评审） | `python contracts/examples/incremental-check/validate_examples.py` → `32 checks passed` | 待合并 |

## 填写规则

1. 使用 `git rev-parse HEAD` 获取完整提交 SHA。
2. “工作内容”描述设计或实现结果，不写“完成任务”等空泛文字。
3. “验证结果”必须包含实际执行的命令和结果摘要。
4. 团队讨论形成的共同决定写入 ADR；各自实现仍按提交作者记录。
