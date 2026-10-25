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

## Gitee 云端运行

| 构建 | 提交 | 结果 | 用例 |
|---|---|---|---|
| [#3](https://gitee.com/yuisawe/nju-devops-2026-a06/gitee_go/pipelines/builds/4749001/view) | `8c27b0e` | 成功，3m8s | 八项通过 |
| [#5](https://gitee.com/yuisawe/nju-devops-2026-a06/gitee_go/pipelines/builds/4749735/view) | `99d20be` | 失败，3m45s | fixed 故意错误判定失败，其余七项通过 |

云端采用 Python 3.13 虚拟环境、锁定依赖、gcc、make、strace。初始化后清除平台预装测试包的 PYTHONPATH，再安装项目依赖。正常与失败日志、结构化结果和截图见 [Gitee 记录](../../evidence/e7/gitee-20261025/)。

native 执行器及原 Docker 执行器的八项回归记录见 [运行记录](../../evidence/e7/native-20261025T101940Z/)。native 回归在服务器工具镜像内执行，真实 Gitee 构建另按上表记录。

## 当前进度

阶段 1–3 完成。阶段 4 已接入真实 Gitee 构建，创建 [实验 PR !1](https://gitee.com/yuisawe/nju-devops-2026-a06/pulls/1)，并处理 main 模板合并冲突。

下一项为通过本机可信控制端回写 check-runs、绑定主分支必需检查、验证失败拦截与恢复。回写使用仓库管理员短期 API 凭据；人工审查和测试各一人仍按现有规则执行。
