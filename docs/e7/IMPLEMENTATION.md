# E7：门禁实现与服务器验证

王胜晟 / 241880099 / A06。分支：`feat/e7-quality-gate`。

## 交付行为

`bash ci/run_e7.sh work/新目录` 执行独立判定、密钥扫描、镜像构建和八项完整门禁，成功与失败均保存日志及归档。单轮门禁内的所有容器固定使用同一镜像 ID。

## 关键改动与使用

- `scripts/run_e7_a_gate.py`：接入课程八项门禁，明确故障场景要求 clean 成功，固定本轮镜像 ID。
- `tests/e7/test_e7_a_gate.py`：保留六项课程判定测试，新增 clean 超时与 build 超时区分测试。
- `services/buildchecker/tests/test_cli.py`：新增 timeout=0 时退出码及 FAILED JSON 回归。
- `ci/run_e7.sh`：统一 CI 入口，通过 pipefail 保留失败码，EXIT 时保存结果与归档。

操作方式见 [运行指南](RUN.md)，Gitee 接入步骤见 [平台说明](GITEE.md)。

## 验证场景

2026-10-25 在 A06 Linux 云服务器执行正常、故意错误判定和恢复三轮：

| 检查 | 正常 | 故意错误判定 | 恢复 |
|---|---|---|---|
| CI 脚本退出码 | 0 | 1 | 0 |
| 门禁通过 | true | false | true |
| 八项结果 | 全部通过 | fixed 项按故意错误要求失败 | 全部通过 |
| 独立判定测试 | 7 项通过 | 7 项通过 | 7 项通过 |
| 服务测试 | 17 passed | 17 passed | 17 passed |
| 超时容器清理 | 完成 | 完成 | 完成 |

三次原始样例均得到精确的 MISSING(main.o, config.h)、REDUNDANT(main.o, unused.h)。修复样例 findings=[]；构建失败、多输出、超时分别得到预期状态。原始 fixture 保留。

故意错误判定是在 fixed 项要求出现发现，以验证失败码传播及日志归档；检测器本身仍对修复样例返回空集合。

## 运行记录

- 服务器：`/root/241880099/buildchecker/work/e7-20261025T094247Z/`。
- [命令与退出码](../../evidence/e7/20261025T094247Z/commands.json)。
- [结果汇总](../../evidence/e7/20261025T094247Z/acceptance.json)。
- [正常门禁](../../evidence/e7/20261025T094247Z/server/normal/gate/gate-result.json)、[故意失败](../../evidence/e7/20261025T094247Z/server/reject/gate/gate-result.json)、[恢复门禁](../../evidence/e7/20261025T094247Z/server/recover/gate/gate-result.json)。
- 三轮完整结果、原始 trace、图、输入、源码快照与文件哈希保留在 [记录目录](../../evidence/e7/20261025T094247Z/)。

## 当前进度

阶段 1–3 完成：方案、门禁实现与服务器集中验收。阶段 4 待接入 Gitee 流水线、强制合并检查及失败 PR 实验。平台页面操作因 Windows 浏览器自动化的 URL 安全检查中止，账号与权限按用户已确认的状态继续接入。
