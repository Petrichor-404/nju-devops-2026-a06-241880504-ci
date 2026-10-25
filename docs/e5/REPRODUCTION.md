# E5：BuildChecker 原始复现

王胜晟 / 241880099 / A06 / A 轨道。运行时间：2026-10-25 16:44（北京时间）。

## 交付行为

在 A06 云服务器使用 E4 镜像完成 Make 构建跟踪。程序输出 `1`，构建退出码 `0`。对照 Make 声明和编译进程的实际读取，得到：

| 类型 | 依赖 | 判断 |
|---|---|---|
| MD | `main.o → config.h` | 编译进程成功只读打开 config.h，main.o 的声明依赖为 main.c 和 unused.h |
| RD | `main.o → unused.h` | main.o 声明依赖 unused.h，本次完整构建中该文件的成功读取数为 0 |

## 关键改动与使用

新增 [采集脚本](../../experiments/e5/reproduce.sh)，沿用学生包 `lab_cloud.py` 的 E5 命令，补充输入哈希、Git 状态、操作系统、工具版本和镜像 ID。样例以只读方式挂载，复制到独立结果目录后构建。

在服务器仓库根目录执行：

```bash
bash experiments/e5/reproduce.sh work/e5-01 e4-buildchecker:241880099
```

每次运行更换结果目录名。

## 运行环境

| 项目 | 实际值 |
|---|---|
| 服务器目录 | `/root/241880099/buildchecker` |
| 分支 | `feat/e5-buildchecker-reproduction` |
| 运行基线提交 | `6ead2b481d3e487e2b3da2939b18c930c76acceb` |
| 本轮脚本 SHA256 | `753796c414f77a3bfc653bd79f7777342ede7e39a1300d7bdcd1527c0e4929e8` |
| 主机 | Ubuntu 22.04.5 LTS，x86_64 |
| 镜像 ID | `sha256:8350df8eb12666aa4502f1de2318a08823aa89e02402fd2b814818d71856cc27` |
| 容器工具 | GCC 包 14.2.0-1，Make 4.4.1，strace 6.13 |

本轮新增脚本和计划以工作区文件运行，版本对应关系见 [Git 状态](../../evidence/e5/20261025T084436Z/source-status.txt)、[输入哈希](../../evidence/e5/20261025T084436Z/input-sha256.txt)及保存的脚本副本。

## 原始记录解读

1. [make-db.txt 第 1061 行](../../evidence/e5/20261025T084436Z/evidence/make-db.txt)声明 `main.o: main.c unused.h`。
2. [t.15 第 1 行](../../evidence/e5/20261025T084436Z/evidence/trace/t.15)执行 `cc -c main.c -o main.o`；第 64 行创建子进程 16。
3. [t.16 第 1 行](../../evidence/e5/20261025T084436Z/evidence/trace/t.16)执行 `cc1`，第 580 行为 `openat(AT_FDCWD, "config.h", O_RDONLY|O_NOCTTY) = 4`，返回文件描述符 4，读取成功。
4. 全部 trace 中 `unused.h` 成功读取数为 0；[程序输出](../../evidence/e5/20261025T084436Z/evidence/program-output.txt)为 `1`。

MD/RD 由本次原始记录人工对照得出，实际依赖按成功只读打开文件的记录建模。教学样例采用单个 Make 进程、每个构建任务一个最终输出；RD 判断针对本次构建配置。多配置、条件包含和代码生成场景需要结合对应运行记录分析。

## 验收结果

| 场景 | 结果 |
|---|---|
| 构建和运行 | 退出码 0，输出 1 |
| Make 声明 | main.o 依赖 main.c、unused.h |
| 编译进程实际读取 | cc1 成功打开 config.h |
| 目标生成 | main.o 生成成功 |
| unused.h 读取情况 | 成功读取数为 0 |
| 样例保留 | 四个输入文件与运行前逐字节一致 |

集中验收的七项判断及具体记录位置见 [acceptance.json](../../evidence/e5/20261025T084436Z/acceptance.json)。

## 文件与进度

- 完整服务器结果：`/root/241880099/buildchecker/work/e5-20261025T084436Z/`。
- 本地完整结果：`work/e5-20261025T084436Z/`，保留生成的可执行文件和目标文件。
- 仓库原始记录：[evidence/e5/20261025T084436Z/](../../evidence/e5/20261025T084436Z/)，保留输入、trace、日志、环境和验收结果；文件哈希见 [sha256.json](../../evidence/e5/20261025T084436Z/sha256.json)。
- 已完成：E5 准备、服务器复现、集中验收和报告。
- 测试与审查：[问题、修复和复核结果](REVIEW.md)。
- 下一项：E6 自动生成实际图、声明图和 MD/RD 报告，修复 Makefile 后复检。
