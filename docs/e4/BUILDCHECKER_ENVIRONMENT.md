# E4：BuildChecker 正式模板

负责人：王胜晟（241880099）；分支：`feat/full-check-contract`。
来源：`E4实验包/A-buildchecker`；模板文件哈希见 [TEMPLATE_SOURCE.json](TEMPLATE_SOURCE.json)。

## 运行

在小组服务器的个人克隆中执行：

```sh
git config --local user.name "241880099"
git config --local user.email "duomaameng@qq.com"
git rev-parse HEAD
make all
```

`make all` 顺序运行 doctor、build、test、smoke、scan，证据保存到同一个 `work/<时间>/`。
镜像名为 `e4-buildchecker:241880099`。`.env` 由 Makefile 生成并设置权限 600。

| 步骤 | 证据 | 核对内容 |
|---|---|---|
| doctor | env.json | problems 为空；Git 身份为本人学号 |
| build | build.log、image.json、toolchain.lock | 镜像构建成功；基础镜像 digest 和工具版本 |
| test | test.log | 模板的 3 项测试通过 |
| smoke | smoke.json | passed 为 true；app_output 为 1；config_h_opened 有记录 |
| scan | secret-scan.txt | 源码、Git 历史、镜像检查通过 |

按 A 组命令手册执行假 Key 检出与清理。另一名组员在自己的目录克隆同一 SHA 重跑，对比工具版本、测试和冒烟结论。
个人运行记录包含学号目录、源码 SHA、成功证据目录和双人对照结论。

## 服务环境

- Dockerfile：`services/buildchecker/Dockerfile`，基础镜像通过镜像站按 digest 固定。
- 服务器适配：Debian 软件包源使用 `https://mirrors.aliyun.com`，基础镜像 digest 和 Python 依赖锁沿用模板。
- 依赖：`requirements-dev.in`、`requirements-dev.lock`，安装使用 `--require-hashes`。
- Compose：app 用户、断网、2 CPU、1 GiB 内存、256 进程、SYS_PTRACE、禁止提权。
- 样本：`fixtures/md-rd/`，实验包提供的 E3 冒烟样本。
- CLI：`python3 -m buildchecker version`、`python3 -m buildchecker smoke`。
- `make shell`：进入容器，`work/` 挂载到 `/app/work`，供 E5 保存原始证据。

## 进度

| 工作 | 状态 |
|---|---|
| 正式 A 模板接入 | 完成 |
| 正式模板服务器运行、假 Key 验证 | 待完成 |
| 另一名组员重跑、结果对照 | 待完成 |

## 历史记录

[2026-10-08 原骨架运行](../../evidence/e4/20261008T073712Z-buildchecker-241880099/README.md)：使用王自宽分支骨架接入 BuildChecker，13 项测试、5 项冒烟及密钥检查通过。
