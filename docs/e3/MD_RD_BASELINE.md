# E3：MD/RD 人工样本与实际观察

负责人：王胜晟；开发分支：`feat/full-check-contract`。

依据：`E3_并行测试基线_20260910.pptx` 第 17–22 页（按文件中的物理页序）。本项对应 `BACKLOG.md` 的 E3-01，不包含王自宽负责的 C0/C1/C2，也不替代蔡利扬负责的公共基线运行器。

## 样本和人工答案

源码位于 `experiments/e3/fixtures/md-rd/`。只判断 `main.o` 的项目内依赖，排除系统头文件，不把本例推广为任意 Makefile 的检测算法。

| 类型 | 目标 → 依赖 | 源码与声明依据 | 预期行为 |
|---|---|---|---|
| MD | `main.o → config.h` | `main.c` 包含 `config.h`，但 `main.o` 的规则没有声明它 | 初始输出 1；只改 VALUE 为 2，增量仍为 1；clean 后为 2 |
| RD | `main.o → unused.h` | Makefile 声明 `unused.h`，但源码没有包含它 | 只改该文件的注释，出现额外编译，程序仍输出 2 |

固定人工答案为 `oracle.json`，标记 `INSTRUCTOR_ORACLE`。它不是 E2 `error-report.schema.json` 的服务响应，不虚构 Job ID 或检测器执行结果。后续真实 BuildChecker 报告应与人工答案比较，不能把人工标签算成自动检测准确率。

E2 的 `contracts/fixtures/missing-dependency/` 是已交接 B06 的单 MD 样本，保留不变；本例同时引入 MD 与 RD。

## Linux 重跑

前置条件：Python 3.9+、Git、GNU Make、C 编译器（`cc`）、strace。先取得含本项文件的仓库提交，再在仓库根目录执行：

```sh
python3 experiments/e3/run_md_rd.py
```

Windows 本地可在 Ubuntu-22.04 中执行：

```powershell
wsl.exe -d Ubuntu-22.04 -- bash -lc "cd /mnt/d/学习资料/Devops/nju-devops-2026-a06 && python3 experiments/e3/run_md_rd.py"
```

每次生成新的 `work/e3-md-rd-<UTC时间>/`，退出码 0 表示本项行为断言和原始跟踪检查通过；失败退出码为 1，仍保存错误及已执行命令。修改和构建只发生在该目录的样本副本中，不修改人工源码。

## 留证据

- `env.json`：真实仓库 HEAD、工作区是否有未提交变更、系统/架构、工具版本、构建配置与命令。
- `input-sha256.json`、`source-snapshot/`、`run_md_rd.py`：本次实际输入的哈希、原始样本和运行器副本。工作区有变更时，HEAD 不能单独代表这些输入；正式提交后应重跑以绑定真实源码版本。
- `commands.json`、`logs/*.stdout.log`、`logs/*.stderr.log`：每条命令的参数、目录、退出码、时长和输出。单条命令超时 60 秒。
- `observations.json`：预期与实际行为、通过/失败及原因。
- `logs/trace.log.*`：`strace -ff -e trace=%file,%process` 原始文件/进程访问记录。
- `logs/config-h-openat.log`：含 `config.h` 的成功 openat 行索引，便于查阅原始日志。
- `logs/make-database.stdout.log`：GNU Make `-pn` 的声明数据库。
- `sample/`：本次构建和修改后的样本，便于追查行为。

原始 openat 日志只证明出现文件访问；尚未实现进程归属分析、构图和路径归一化，不能据此宣布 BuildChecker 已实现。

`work/` 已被仓库忽略。选取正式证据时，应保留本次目录、真实提交、输入哈希和环境的对应关系，不以截图替代日志。另一名同学按本文重跑并核对结果后，才有独立重跑证据。

## 与 E4 的交接

本样本源码可用于 A 组 E4 冒烟测试：容器内跟踪 make，确认读取 `config.h`，运行 `app` 输出 1。镜像 digest、依赖锁文件、非 root 用户、Compose 限制、密钥检查和两名组员重跑属于 E4，不能用本地 WSL 行为通过代替。

目前尚未取得课程 A-buildchecker 模板，公共骨架是否由组长整合也未确认。接入时应协调现有 `services/build-checker/` 规划与课件 `services/buildchecker/` 命名，避免同时维护两套路径。

## 本次本地观察

2026-10-08 在本机 WSL Ubuntu-22.04 中完成一次运行：GNU Make 4.3、cc 11.4.0、strace 5.16、Python 3.10.12。

- 初始输出 `1`。
- `config.h` 改为 VALUE 2 后，增量输出 `1`，`main.o` 未更新；clean 构建输出 `2`。
- 只改 `unused.h` 注释后，出现编译 `main.c` 和链接命令，`main.o` 更新时间增加，输出仍为 `2`。
- 原始跟踪含成功的 `openat(AT_FDCWD, "config.h", O_RDONLY|O_NOCTTY)`；全部行为断言通过。

这只是本地观察。源码尚未提交，运行记录明确标记工作区有变更并保留输入哈希及快照；没有课程服务器、E4 容器或另一名组员重跑证据。正式交付需绑定包含本项文件的实际提交。
