# E5：BuildChecker 原始复现计划

## 目标

在 A06 云服务器采集 GNU Make 构建的原始记录，比较 `main.o` 的声明依赖与实际读取，解释 MD 和 RD。

## 任务、负责人和依赖

负责人：王胜晟（241880099）。使用原仓库分支 `feat/e5-buildchecker-reproduction`。

| 阶段 | 任务 | 依赖 | 完成标准 |
|---|---|---|---|
| 1：准备 | 阅读 A 轨道要求，接入 E5 采集脚本 | 学生实验包、E4 样例 | 保留样例原文件，每次运行创建独立目录 |
| 2：复现 | 在云服务器运行 Make 和 strace | E4 BuildChecker 镜像 | 保存镜像 ID、工具版本、Make 数据库、trace、程序输出与退出码 |
| 3：验收与报告 | 对照原始记录解释 MD/RD，整理报告 | 本人的 E5 运行结果 | 输出为 1；定位 config.h 成功读取和 unused.h 声明，逐项记录验收结果 |

## 排期

本轮依次完成三个阶段。E6 自动检测、修复复检和 E7 门禁按各自实验安排推进。

三个阶段已于 2026-10-25 完成，执行结果见 [复现报告](REPRODUCTION.md)。

## 运行

在仓库根目录执行：

```bash
bash experiments/e5/reproduce.sh work/e5-01 e4-buildchecker:241880099
```

每次运行使用新的结果目录。脚本使用镜像 ID 执行容器，输入样例只读挂载，再复制到结果目录构建。

## 集中验收清单

- 构建退出码为 0，程序输出为 `1`。
- `make-db.txt` 包含 `main.o: main.c unused.h`。
- 编译进程 trace 包含成功打开 `config.h` 和生成 `main.o` 的记录。
- 当前样例的 trace 中 `unused.h` 读取数为 0。
- 原始样例哈希保持一致，结果文件可从报告定位。

## 参考材料

`DevOps_20261020_Course/02_学生实验/DevOps_1020_Student_Cloud.zip` 中的 `docs/02_A轨道操作指南.md` 和 `labs/A-buildchecker/scripts/lab_cloud.py`。采集命令沿用其中 E5 流程，并补充版本与输入记录。
