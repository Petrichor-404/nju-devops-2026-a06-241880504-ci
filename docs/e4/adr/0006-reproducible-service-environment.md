# ADR-0006：可重复的服务工程环境

- 日期：2026-10-07；BuildChecker 接入：2026-10-08。
- 基础骨架：王自宽；BuildChecker 接入：王胜晟。
- 状态：已采用。

## 决策

1. 两个服务位于 services/echecker 和 services/buildchecker，共用参数化 Dockerfile 与 Compose。
2. Python 基础镜像按 digest 固定；系统工具版本通过 dpkg-query 导出到 toolchain.lock。
3. 镜像测试依赖采用 requirements-dev.in 和带 SHA-256 的 requirements-dev.lock；宿主契约校验依赖位于 requirements-dev.txt。
4. 镜像使用 app 用户；Compose 配置断网、资源限制、SYS_PTRACE 和禁止提权。
5. Makefile 串行执行 doctor、build、test、smoke、scan，使用 pipefail 传播错误。
6. 每次运行创建新的 work 证据目录；容器运行器记录退出码、处理超时、取回证据并清理容器。
7. 密钥检查扫描源码、Git 历史和 Docker 构建命令，输出掩码；FAIL 和 INCOMPLETE 返回非零码。

## 验证

| 服务 | 单元测试 | 冒烟 |
|---|---|---|
| BuildChecker | 13 passed | 5 项通过，app 输出 1 |
| EChecker | 14 passed | 11/11 |

BuildChecker 环境自检 0 告警，三项密钥规则扫描 PASS，假 Key 负例检出。

证据：[2026-10-08 运行记录](../../../evidence/e4/20261008T073712Z-buildchecker-241880099/README.md)。
操作：[环境说明](../ENVIRONMENT.md)。
