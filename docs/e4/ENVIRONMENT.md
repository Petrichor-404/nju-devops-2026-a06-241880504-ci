# E4 可重复工程环境

BuildChecker 和 EChecker 共用 Dockerfile、Compose、Makefile、依赖锁和环境脚本。

## 环境记录

| 项目 | 实现 | 记录 |
|---|---|---|
| 宿主机 | 系统、架构、Docker、Git 身份和源码哈希 | env.json |
| 基础镜像 | python:3.13-slim 按 digest 固定 | Dockerfile、build.log、image.json |
| 系统工具 | gcc、make、libc6-dev、strace、git；构建时导出版本 | toolchain.lock |
| Python 依赖 | 8 个包固定版本和 SHA-256，使用 --require-hashes 安装 | requirements-dev.lock |
| 运行参数 | app 用户，断网，2 CPU、1 GiB、256 进程、SYS_PTRACE、禁止提权 | compose.yaml |

基础镜像：`python:3.13-slim@sha256:bf44cdfcb76cd3b41e879bc058fc37ec5872002ccfde7fcb765e218cde0cd79c`。

## 命令与证据

```sh
make SERVICE=buildchecker STUDENT_ID=<学号> all
make SERVICE=echecker STUDENT_ID=<学号> all
```

| 步骤 | 产物 |
|---|---|
| doctor | env.json |
| build | compose.json、build.log、image.json、toolchain.lock |
| test | test.log |
| smoke | smoke.json、smoke.log；BuildChecker 原始跟踪目录 |
| scan | secret-scan.txt |

单次 all 的五步串行执行，证据写入新的 `work/<UTC时间>/`，选取结果保存到 `evidence/e4/`。
容器运行器记录退出码、处理超时、取回证据并清理容器。Makefile 使用 Bash pipefail。

## 密钥检查

`.gitignore` 排除 `.env` 和 `.env.local`，`.dockerignore` 排除 `.env` 和 `.env.*`。
扫描范围为当前源码、Git 历史和 Docker history 构建命令；命中内容仅显示前 4 个字符。
结果为 PASS、FAIL 或 INCOMPLETE，后两者返回非零退出码。

## 验证记录

- [BuildChecker 本轮](../../evidence/e4/20261008T073712Z-buildchecker-241880099/README.md)：13 项测试、5 项冒烟、三项密钥扫描通过；假 Key 负例检出。附 EChecker 14 项测试和 11 项冒烟回归。
- [EChecker 初次容器运行](../../evidence/e4/20261007T040418Z-wsl2-ubuntu22.04-amd64-docker/README.md)：镜像构建、14 项测试、11 项冒烟、三项密钥扫描通过。

BuildChecker 操作说明：[BUILDCHECKER_ENVIRONMENT.md](BUILDCHECKER_ENVIRONMENT.md)。
决策记录：[ADR-0006](adr/0006-reproducible-service-environment.md)。
