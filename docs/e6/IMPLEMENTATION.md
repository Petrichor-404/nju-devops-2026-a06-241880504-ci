# E06：BuildChecker 自动检测

王胜晟 / 241880099 / A06。2026-10-25 17:04（北京时间）在 A06 云服务器执行。

## 交付行为

BuildChecker 0.2.0 提供 `full-check` 命令：在独立副本中执行 clean build，自动生成实际图、声明图、进程记录和 MD/RD 报告。原始样例精确检出两条错误，修复副本结果为 `findings=[]`。

| 场景 | 检测状态 | 发现 | CLI 退出码 |
|---|---|---|---|
| 原始样例 | SUCCEEDED | MISSING(main.o, config.h)、REDUNDANT(main.o, unused.h) | 1 |
| 修复副本 | SUCCEEDED | 空集合 | 0 |
| 构建目标错误 | FAILED | clean=0、build=2 | 1 |

运行入口启用 `--fail-on-findings`，将检测到依赖错误与执行失败通过 JSON status 区分。

## 关键改动与使用

- [fullcheck.py](../../services/buildchecker/buildchecker/fullcheck.py)：接入课程分析器，处理进程归属、目录继承、路径过滤、Make 声明和图差集。
- [cli.py](../../services/buildchecker/buildchecker/cli.py)：保留 version/smoke，新增 full-check。
- [run_e6.py](../../scripts/run_e6.py)：按镜像 ID 执行容器，保存命令、源码哈希、输入副本、退出码和报告状态；fixed 模式仅修改副本 Makefile。
- [参考文件清单](TEACHING_REFERENCE.json)：保存课程压缩包、分析器、参考测试及校验脚本的 SHA256。

构建与操作步骤见 [运行指南](RUN.md)。修复前后的副本分别从原始 fixture 创建，哈希对照确认仅 `Makefile` 变化。

## 验证场景

| 验收项 | 实际结果 |
|---|---|
| 服务测试 | 15 passed：保留原有 3 项，接入课程 12 项解析测试 |
| version/smoke | 版本 0.2.0，smoke passed=true、输出 1 |
| 修复前后 | 精确两条发现 → 空集合；退出码 1 → 0 |
| 输入对照 | 文件集合一致，仅 Makefile 哈希变化，原始 fixture 保留 |
| 原始图与记录 | 两轮实际图边均对应成功只读 open；声明图行号与 Make 数据库一致 |
| 任务归属 | config.h 的读进程与 main.o 的写进程归入同一 recipe 任务 |
| 图差集复核 | 从两张图独立计算出的错误集合与报告逐项一致 |
| 运行版本 | 两轮使用相同镜像 ID，源码快照与运行哈希一致 |
| 构建失败 | make missing-target 返回 2，报告为 FAILED |

失败场景首轮遇到测试容器写入挂载目录的权限问题，调整该测试命令的运行用户后单独重跑，实际构建错误被正确报告。两轮测试日志保存在同一记录目录。

## 运行记录

- 分支：`feat/e06-buildchecker-mvp`。
- 运行基线：`8b91aa0d101b700b319ac372360c6b59525808e9`，叠加本轮源码文件；文件版本由 [源码快照与哈希](../../evidence/e6/20261025T090412Z/source-sha256.json)对应。
- 镜像：`sha256:72dabf6f14333ac620b930e3293c0b0e54a718590a4ed8591c85c7cc8a1aa5eb`。
- 服务器目录：`/root/241880099/buildchecker/work/e06-20261025T090412Z/`。
- 原始记录：[evidence/e6/20261025T090412Z/](../../evidence/e6/20261025T090412Z/)。
- 修复前：[findings.json](../../evidence/e6/20261025T090412Z/server/before/evidence/findings.json)。
- 修复后：[findings.json](../../evidence/e6/20261025T090412Z/server/after/evidence/findings.json)。
- 验收结果：[acceptance.json](../../evidence/e6/20261025T090412Z/acceptance.json)；命令与退出码：[commands.json](../../evidence/e6/20261025T090412Z/commands.json)。

## 当前进度

E06 方案、实现、集中验收和报告已完成。支持单个 Make 进程、每任务一个最终输出及项目内文件；实际依赖按成功只读打开文件建模，RD 对应当前构建配置。下一项为 E7 的扩展测试、重复检测矩阵与 CI 门禁。

提交前测试与审查修复了 make -C 路径基准，最终服务测试为 16 passed，健康子目录真实构建返回空发现。详细问题、修复与运行记录见 [测试与审查](REVIEW.md)。
