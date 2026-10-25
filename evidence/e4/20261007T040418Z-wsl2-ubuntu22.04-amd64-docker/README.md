# EChecker E4 容器运行：2026-10-07 04:04 UTC

来源：feat/incremental-contract。
仓库提交：90dbcbb56f58f7b2e28082ec07e922818a215c39。
环境：WSL2 x86_64，Docker 29.1.3、Compose v2.40.3；宿主 Python 3.10.12。

执行：make doctor build test smoke scan。

| 步骤 | 结果 | 证据 |
|---|---|---|
| doctor | 保存环境及 Git 身份告警 | env.json |
| build | e4-echecker:local 构建成功，用户 app | build.log、image.json |
| test | 14 passed | test.log |
| smoke | 11/11 | smoke.json |
| scan | 三项 PASS | secret-scan.txt |

基础镜像：python:3.13-slim@sha256:bf44cdfcb76cd3b41e879bc058fc37ec5872002ccfde7fcb765e218cde0cd79c。
镜像工具：GCC 14.2、Make 4.4.1、strace 6.13、Git 2.47.3，完整版本见 toolchain.lock。

实现修正：测试依赖拆分为 8 个纯 Python 包；样例路径向上搜索；镜像摘要解析支持对象和数组；冒烟输出 JSON；扫描接收镜像名。
