# E3：MD/RD 人工样本与实际观察

负责人：王胜晟；开发分支：`feat/full-check-contract`。

依据：`E3_并行测试基线_20260910.pptx` 第 17–22 页（按文件中的物理页序）。本项对应 `BACKLOG.md` 的 E3-01。

## 样本和人工答案

源码位于 `experiments/e3/fixtures/md-rd/`。判断范围为 `main.o` 的项目源码与头文件依赖。

| 类型 | 目标 → 依赖 | 源码与声明依据 | 预期行为 |
|---|---|---|---|
| MD | `main.o → config.h` | `main.c` 包含 `config.h`，`main.o` 的规则遗漏该依赖 | 初始输出 1；只改 VALUE 为 2，增量仍为 1；clean 后为 2 |
| RD | `main.o → unused.h` | Makefile 声明 `unused.h`，源码的项目内 include 为 `config.h` | 只改该文件的注释，出现额外编译，程序仍输出 2 |

人工答案保存在 `oracle.json`，来源标记为 `INSTRUCTOR_ORACLE`。

## Linux 重跑

前置条件：Python 3.9+、Git、GNU Make、C 编译器（`cc`）、strace。先取得含本项文件的仓库提交，再在仓库根目录执行：

```sh
python3 experiments/e3/run_md_rd.py
```

Windows 本地可在 Ubuntu-22.04 中执行：

```powershell
wsl.exe -d Ubuntu-22.04 -- bash -lc "cd /mnt/d/学习资料/Devops/nju-devops-2026-a06 && python3 experiments/e3/run_md_rd.py"
```

每次生成新的 `work/e3-md-rd-<UTC时间>/`，退出码 0 表示本项行为断言和原始跟踪检查通过；失败退出码为 1，仍保存错误及已执行命令。修改和构建在样本副本中执行。

## 留证据

- `env.json`：真实仓库 HEAD、工作区是否有未提交变更、系统/架构、工具版本、构建配置与命令。
- `input-sha256.json`、`source-snapshot/`、`run_md_rd.py`：实际输入哈希、原始样本和运行器副本。
- `commands.json`、`logs/*.stdout.log`、`logs/*.stderr.log`：每条命令的参数、目录、退出码、时长和输出。单条命令超时 60 秒。
- `observations.json`：预期与实际行为、通过/失败及原因。
- `logs/trace.log.*`：`strace -ff -e trace=%file,%process` 原始文件/进程访问记录。
- `logs/config-h-openat.log`：含 `config.h` 的成功 openat 行索引，便于查阅原始日志。
- `logs/make-database.stdout.log`：GNU Make `-pn` 的声明数据库。
- `sample/`：本次构建和修改后的样本，便于追查行为。

`work/` 已被仓库忽略。证据通过运行目录、仓库提交、输入哈希和环境记录关联。

## 与 E4 的交接

E4 冒烟使用本样本：容器内跟踪 make，读取 `config.h`，运行 `app` 输出 1。

2026-10-08 采用 `origin/feat/incremental-contract` 的 E4 骨架作为基础。BuildChecker 使用 `services/buildchecker/`，与课件及同学现有 `services/echecker/` 布局一致，接入方法见 `docs/e4/BUILDCHECKER_ENVIRONMENT.md`。

## 本次本地观察

2026-10-08 在本机 WSL Ubuntu-22.04 中完成一次运行：GNU Make 4.3、cc 11.4.0、strace 5.16、Python 3.10.12。

- 初始输出 `1`。
- `config.h` 改为 VALUE 2 后，增量输出 `1`，`main.o` 未更新；clean 构建输出 `2`。
- 只改 `unused.h` 注释后，出现编译 `main.c` 和链接命令，`main.o` 更新时间增加，输出仍为 `2`。
- 原始跟踪含成功的 `openat(AT_FDCWD, "config.h", O_RDONLY|O_NOCTTY)`；全部行为断言通过。

E3-01 提交：`72729d9952720ac4203ba3e8e1930a91ad4a0d4a`。运行记录保存输入哈希、源码快照和环境。
