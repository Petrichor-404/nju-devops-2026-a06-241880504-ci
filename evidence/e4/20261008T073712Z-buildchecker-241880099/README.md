# BuildChecker E4 运行：2026-10-08 15:37

执行者：241880099。环境：WSL Ubuntu-22.04、Docker 29.1.3。

```sh
DOCKER_CONFIG=/mnt/d/学习资料/Devops/nju-devops-2026-a06/work/docker-cli \
  make SERVICE=buildchecker STUDENT_ID=241880099 all
```

| 项目 | 结果 | 证据 |
|---|---|---|
| 环境 | doctor 0 告警，local 学号和邮箱配置 | env.json |
| 镜像 | e4-buildchecker:241880099，用户 app | build.log、image.json |
| 配置与工具 | 资源限制、工具版本 | compose.json、toolchain.lock |
| 测试 | 13 passed | test.log |
| 冒烟 | 5 项通过；读取 config.h、生成 main.o/app、输出 1 | smoke.json、buildchecker-smoke/ |
| 密钥扫描 | 三项 PASS | secret-scan.txt |
| 假 Key 负例 | 检出、退出码 1、输出掩码，探针已移除 | secret-scan-negative.txt |
| EChecker 回归 | 构建成功；14 项测试、11 项冒烟通过 | echecker-build.log、echecker-test.log、echecker-smoke.json |

运行时 HEAD：72729d9952720ac4203ba3e8e1930a91ad4a0d4a。
env.json 保存工作区状态及 source_sha256，source-snapshot 保存对应源码。发布时逐项核对源码哈希。
sha256.json 覆盖主证据和源码快照；本 README 及随后补充的 EChecker 回归文件单独保存。

EChecker 构建与测试来自 work/20261008T073140937463509Z，JSON 冒烟来自 work/20261008T073952855111583Z。
