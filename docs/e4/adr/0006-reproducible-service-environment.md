# ADR-0006：BuildChecker 采用正式 E4 模板

- 状态：Accepted
- 日期：2026-10-08
- 决策方：A06（王胜晟）

## 决策

采用 `E4实验包/A-buildchecker` 的服务、Dockerfile、Compose、Makefile、锁文件、环境脚本和冒烟样本。
根目录 `make all` 运行 BuildChecker。`make shell` 为 E5 提供容器工作目录。
保留 E2 契约、E3 实验、EChecker 服务代码和原骨架运行证据。

## 进度

正式模板已接入；服务器运行和假 Key 验证通过，双人对照待完成。
