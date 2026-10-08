# E4：BuildChecker 环境骨架

负责人：王胜晟（241880099）；分支：`feat/full-check-contract`。
基础骨架来自王自宽的 `origin/feat/incremental-contract`。

## 实现

| 文件 | 功能 |
|---|---|
| `services/buildchecker/buildchecker/cli.py` | `info` 输出服务信息；`smoke` 执行环境冒烟 |
| `services/buildchecker/buildchecker/smoke.py` | 复制 E3 样本，执行 Make、strace 和 app，保存命令、日志与输入哈希 |
| `services/buildchecker/tests/` | 13 项测试，覆盖失败退出码、超时、证据保护和密钥扫描 |
| `Dockerfile` | 按 SERVICE 复制服务代码，固定基础镜像 digest，按哈希安装依赖，以 app 用户运行 |
| `compose.yaml` | BuildChecker 与 EChecker 服务；断网、2 CPU、1 GiB 内存、256 进程、SYS_PTRACE、禁止提权 |
| `Makefile` | 串行执行五步，使用 pipefail 传播错误，写入独立证据目录 |
| `scripts/run_container.py` | 容器超时控制、证据取回、清理，以及 stdout 与管理日志分离 |
| `scripts/secret_scan.py` | 扫描当前源码、Git 历史和 Docker 构建命令，输出掩码及状态 |

## 运行

环境：Linux、Git、GNU Make、Docker 引擎和 Compose。测试依赖在镜像内按 `requirements-dev.lock` 安装。

```sh
make SERVICE=buildchecker STUDENT_ID=<学号> all
```

五个步骤为 `doctor`、`build`、`test`、`smoke`、`scan`，可分别执行。单次 all 共用 `work/<UTC时间>/`；指定 `WORK=work/<运行目录>` 可关联同一次证据。

本机使用通过官方 SHA-256 校验的 Compose v5.6.0 独立插件：

```sh
DOCKER_CONFIG=/mnt/d/学习资料/Devops/nju-devops-2026-a06/work/docker-cli \
  make SERVICE=buildchecker STUDENT_ID=241880099 all
```

构建超时 600 秒，容器执行默认超时 120 秒，BuildChecker 冒烟总超时 60 秒。

## 运行结果

2026-10-08，本机 WSL Docker 运行：

| 项目 | 结果 |
|---|---|
| 环境自检 | 0 告警 |
| BuildChecker 单元测试 | 13 passed |
| BuildChecker 冒烟 | 5 项通过；读取 config.h，生成 main.o/app，程序输出 1 |
| 密钥规则扫描 | 三项 PASS |
| 假 Key 负例 | 检出、退出码 1、输出掩码 |
| EChecker 回归 | 镜像构建成功；14 项测试、11 项冒烟通过；结果 JSON 可解析 |

证据及源码快照：[本轮记录](../../evidence/e4/20261008T073712Z-buildchecker-241880099/README.md)。

## 进度

| 工作 | 状态 |
|---|---|
| 服务接入、测试、冒烟、密钥检查 | 完成 |
| 提交与推送 | 待完成 |
| 提交后重跑、另一名组员对照 | 待完成 |
