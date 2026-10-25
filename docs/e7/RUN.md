# E7 门禁运行指南

## 环境要求

Linux 主机具有 Bash、Git、Python 3、Docker CLI 和可用 Docker 引擎，允许容器使用 SYS_PTRACE。使用 A06 个人目录运行，结果保存到新的 work 子目录。

## 最短操作步骤

正常门禁：

```bash
bash ci/run_e7.sh work/e7-normal
```

故意要求修复样例仍有错误，预期流水线退出码为 1：

```bash
FAIL_DEMO=true bash ci/run_e7.sh work/e7-reject
```

恢复正常判定，预期退出码为 0：

```bash
bash ci/run_e7.sh work/e7-recover
```

## 成功标志

- 独立判定测试通过。
- gate/gate-result.json 中正常与恢复两轮 passed=true，八项全部通过。
- 故意错误判定轮 passed=false，fixed 项指出预期故意设置错误。
- gate/results.csv 包含服务测试、三次原始样例、修复、构建失败、多输出、超时共八项。
- 每轮均保存 ci-result.json、源码哈希、镜像 ID、日志和同名 tar.gz 归档。

## 常见故障

| 表现 | 处理 |
|---|---|
| 目录已存在 | 使用新的结果目录 |
| Docker 无法连接 | 确认引擎与当前用户的 Docker 权限 |
| 服务测试失败 | 查看 gate/unit-tests/stdout.log 与 stderr.log |
| 超时场景判定失败 | 查看 timeout 的 findings.json，确认 clean 成功及构建超时状态 |
| 原始样例发现集合变化 | 对照原始输入、Make 数据库和 trace 行定位 |

## 进一步配置

通过 IMAGE 设置本轮构建标签，门禁在运行前解析为固定镜像 ID。已有镜像时可直接执行 `python3 scripts/run_e7_a_gate.py --image 镜像 --out work/新目录`。

Gitee 自定义构建使用 native 模式：准备 Python 3.13、按 requirements-dev.lock 安装依赖，并安装 gcc、make、libc6-dev、strace、git 后，执行：

```bash
E7_RUNTIME=native bash ci/run_e7.sh work/e7-ci
```

两种执行方式共用八项用例和判定。Docker 模式记录镜像 ID；native 模式使用当前 checkout 的源码并记录源码哈希、工具版本和原始 trace。

Gitee 平台接入步骤见 [Gitee 接入](GITEE.md)。
