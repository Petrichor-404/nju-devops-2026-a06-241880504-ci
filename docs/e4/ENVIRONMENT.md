# E4 可重复工程环境

BuildChecker 采用 `E4实验包/A-buildchecker` 正式模板。

| 文件 | 用途 |
|---|---|
| services/buildchecker/Dockerfile | 基础镜像 digest、工具清单、依赖哈希、app 用户 |
| compose.yaml | BuildChecker 构建入口及资源限制 |
| Makefile | doctor、build、test、smoke、scan、all、shell、lock、clean |
| requirements-dev.in / .lock | Python 测试依赖与哈希 |
| scripts/doctor.py | 系统、Docker 和 Git 身份记录 |
| scripts/secret_scan.py | 源码、Git 历史与镜像密钥检查 |
| fixtures/md-rd/ | 正式模板的冒烟样本 |
| work/<时间>/ | 个人运行证据 |

运行步骤与进度见 [BuildChecker 说明](BUILDCHECKER_ENVIRONMENT.md)。
模板来源与文件哈希见 [TEMPLATE_SOURCE.json](TEMPLATE_SOURCE.json)。

2026-10-08 服务器运行通过，源码 SHA 为 `6ead2b481d3e487e2b3da2939b18c930c76acceb`；成功证据目录为 `/root/241880099/buildchecker/work/20261008-185405/`。3 项测试、冒烟和密钥检查通过，假 Key 检出与清理完成；双人对照待完成。

## 历史实现

`services/echecker/` 和根目录 `Dockerfile` 保留原 EChecker 实现。
[2026-10-07 EChecker 运行](../../evidence/e4/20261007T040418Z-wsl2-ubuntu22.04-amd64-docker/README.md)与
[2026-10-08 原 BuildChecker 运行](../../evidence/e4/20261008T073712Z-buildchecker-241880099/README.md)保留对应源码与运行结果。
