# E06 测试与审查

2026-10-25。审查范围为检测器、CLI、运行入口、修复前后校验和 E06 运行记录。

## 问题与修复

| 问题 | 代码位置 | 影响 | 修复 | 复核结果 |
|---|---|---|---|---|
| make -C 的声明路径基准与实际图不一致 | `fullcheck.py` 的 execution_graph、declaration_graph、analyze | 健康子目录构建产生三条 MISSING 误报 | 保存 Make 启动 recipe 时的目录，将声明目标、普通依赖和 phony 统一为项目根相对路径 | 真实 make -C 构建 findings=[]、退出码 0；新增子目录与 phony 回归通过 |

首次修正采用 Make 退出时的目录，真实构建显示 GNU Make 在退出前切回原目录；最终修正使用 recipe 启动时的目录。两轮运行日志分别保留在 first-correction 与 regression 目录。

## 测试结果

| 检查 | 结果 |
|---|---|
| 现有镜像与本地源码 | 容器包文件 SHA256 一致 |
| 修复前后检测 | 原始样例精确两条发现，修复副本为空；输入仅 Makefile 变化 |
| 运行入口 | 重复目录拒绝覆盖；timeout=0 返回 FAILED |
| 缺陷复现 | 健康 make -C 样例产生三条 MISSING |
| 修复后服务测试 | 16 passed |
| 子目录真实构建 | clean/build 成功，findings=[]、退出码 0 |
| 原始样例相关回归 | 原始退出码 1、修复副本退出码 0，报告对照通过 |

执行命令与原始记录见 [审查记录目录](../../evidence/e6/review-20261025/)、[最终回归命令](../../evidence/e6/review-20261025/regression/commands.json)。课程参考文件与本轮修正的哈希见 [参考文件记录](TEACHING_REFERENCE.json)。
