# BuildChecker E4 运行：2026-10-08 15:28

执行者：241880099。环境：WSL Ubuntu-22.04、Docker 29.1.3。

```sh
DOCKER_CONFIG=/mnt/d/学习资料/Devops/nju-devops-2026-a06/work/docker-cli \
  make SERVICE=buildchecker STUDENT_ID=241880099 all
```

结果：doctor 0 告警；镜像构建成功，用户 app；13 项测试、5 项冒烟通过，app 输出 1；三项密钥扫描 PASS；假 Key 负例检出、退出码 1、输出掩码。

env.json 保存运行时 HEAD、工作区状态和源码哈希，source-snapshot 保存对应源码，sha256.json 保存证据与快照哈希。

最终版本：[15:37 运行记录](../20261008T073712Z-buildchecker-241880099/README.md)。
