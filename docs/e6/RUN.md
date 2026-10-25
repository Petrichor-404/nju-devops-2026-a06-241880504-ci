# E06 运行指南

## 环境要求

在 A06 Linux 云服务器的个人仓库目录执行，使用 E4 已配置的 Docker、Git 和 Python 3。镜像内包含 GNU Make、GCC、strace 和锁定的 Python 依赖。

## 最短操作步骤

构建 E06 镜像：

```bash
docker build \
    -f services/buildchecker/Dockerfile \
    -t e6-buildchecker:241880099 .
```

检测原始样例，预期退出码为 1：

```bash
python3 scripts/run_e6.py --out work/e6-before
```

检测修复副本，预期退出码为 0，再对照两份报告：

```bash
python3 scripts/run_e6.py --fixed --out work/e6-after
python3 scripts/verify_e6_evidence.py \
    --before work/e6-before/evidence/findings.json \
    --after work/e6-after/evidence/findings.json
```

## 成功标志

- 原始样例：status=SUCCEEDED，精确返回 MISSING(main.o, config.h)、REDUNDANT(main.o, unused.h)。
- 修复副本：status=SUCCEEDED，findings=[]。
- 校验脚本：passed=true，changed_inputs=["Makefile"]。
- 每次运行目录包含镜像 ID、命令、源码哈希、输入副本、两张图、进程记录、trace、Make 数据库和报告。

## 常见故障

| 表现 | 处理 |
|---|---|
| 结果目录已存在 | 更换 --out，保留旧目录 |
| Docker 镜像不存在 | 先执行构建命令，或通过 --image 指定实际镜像 |
| 退出码为 1 | 读取 run-result.json 与 findings.json；SUCCEEDED 对应检测到依赖错误，FAILED 对应执行或分析失败 |
| status=TIMED_OUT | 查看构建日志与 trace，按新目录重跑 |
| error_code=UNSUPPORTED | 按报告描述核对任务输出、Make 进程和路径形式 |

## 进一步配置

直接调用容器内 `python3 -m buildchecker full-check --help` 查看 --clean-command、--build-command、--timeout 和 --fail-on-findings。E06 运行入口固定使用 --fail-on-findings，并将 Docker 实际退出码与 JSON 状态一同保存。

模块划分、教学范围及后续扩展见 [设计方案](DESIGN.md)。
