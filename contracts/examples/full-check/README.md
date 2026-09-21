# FULL_CHECK 契约样例

这里的 JSON 用于核对 E2 接口，不是 BuildChecker 实际运行后的实验结果。所有样例围绕同一个假设：生成 `main.o` 时实际读取了 `main.c` 和 `config.h`，而 Makefile 声明了 `main.c` 和 `unused.h`。因此 `config.h` 是 MISSING，`unused.h` 是 REDUNDANT。

## 样例及预期

| 文件 | 预期 | 检查点 |
| --- | --- | --- |
| `request-valid.json` | 有效 | 完整提交 SHA、镜像、配置、clean/build 命令和超时齐全。 |
| `request-invalid-job-type.json` | 拒绝 | `FULL_CHECK` 端点不能接收 `REPAIR` 类型。 |
| `request-invalid-commit.json` | 拒绝 | 缺少仓库提交 SHA。 |
| `request-invalid-image.json` | 拒绝 | 缺少可运行镜像引用。 |
| `job-queued.json` | 有效 | 服务已受理，任务处于 `QUEUED`。 |
| `job-succeeded.json` | 有效 | 虽然发现 MD/RD，任务仍为 `SUCCEEDED`，并引用三类必需产物。 |
| `job-failed.json` | 有效 | clean build 执行失败写入系统 `error`。 |
| `job-invalid-success-output.json` | 拒绝 | 成功结果缺少声明依赖图引用。 |
| `job-invalid-failed-no-error.json` | 拒绝 | `FAILED` 任务缺少系统 `error`。 |
| `actual-graph.json` | 元数据与边检查通过 | 实际图包含 `main.o` 对 `config.h` 的依赖。 |
| `declared-graph.json` | 元数据与边检查通过 | 声明图包含 `main.o` 对 `unused.h` 的依赖。 |
| `error-report.json` | 有效 | 包含一条 MISSING 和一条 REDUNDANT，且各有证据。 |
| `error-report-invalid-detector.json` | 拒绝 | BuildChecker 报告不能把检测器写成 `ECHECKER`。 |

## 在 Windows PowerShell 中复现

在仓库根目录执行：

```powershell
& 'C:\Users\duoma\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r contracts/examples/full-check/requirements.txt
& .\.venv\Scripts\python.exe contracts/examples/full-check/validate_examples.py
```

如已有 Python 3.12，也可用其可执行文件替换第一行的本机路径。校验器使用支持 Draft 2020-12 的 `jsonschema`，只从本仓库加载公共与专项 Schema，不从网络获取 Schema。每个预期有效的样例必须通过；每个预期无效的样例必须被拒绝。脚本还会核对图、报告、产物引用与 Job 的提交、配置和生产任务是否一致，并用一次内存中的错误提交号验证这项核对确实能发现不一致。

图文件暂按本组 E2 样例检查必需元数据和指定边；它们尚无独立、可复用的 JSON Schema。A06 后续需要与 EChecker 负责人确定共享图格式，再把专项 Schema 接入项目级 `scripts/validate.py`。
