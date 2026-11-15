# E11–E12 A06 交接

## 用途

E11-A 将基线提交的 BuildChecker 实际依赖图接入 EChecker 缓存，生成目标提交的增量报告。E12 样例使用该报告生成修复输入，再进行构建与动态重检。

课程接口版本为 `e11e12-1`，与 [E2 公共契约](../e2/INTERFACE_CONTRACT.md)的 `1.0.0` 字段结构不同。A06/B06 已确认的 E2 DRAFT 和 REPAIR 基线分别见 [DRAFT 交接](../e2/DRAFT_TO_BUILDCHECKER.md)和 [EChecker 交接提案](../e2/ECHECKER_TO_MDFIXER.md)。实际联调需要双方确定转换方式、配置标识和产物读取方式。

## 权限与准备

在 Linux 服务器安装 Docker、Git 和 Python 3，设置仓库本地 Git 用户名为数字学号。运行 `python3 run_e11e12.py build` 和 `python3 run_e11e12.py prepare`，然后用 `python3 run_e11e12.py serve --port 8081` 启动服务。宿主机仅绑定 `127.0.0.1`；其他机器通过 SSH 转发访问。仓库、候选文件和固定报告位于服务器的 `data/` 下。

## 请求与响应

`POST /v1/jobs`：`input` 使用准备步骤生成的请求，路径是服务容器内的路径。以下示例中提交 SHA 需替换为该数据集的完整提交。

```json
{
  "idempotency_key": "e11-a-01",
  "input": {
    "mode": "e11-a",
    "repo": "/course/data/integration-sample/repo",
    "base": "<基线完整 SHA>",
    "target": "<目标完整 SHA>"
  }
}
```

```json
{
  "schema_version": "e11e12-1",
  "job_id": "job-<任务编号>",
  "status": "QUEUED",
  "idempotency_key": "e11-a-01",
  "request_hash": "<请求 SHA256>"
}
```

`GET /v1/jobs/{job_id}` 查询任务；`GET /v1/jobs/{job_id}/artifacts` 返回结果和产物清单；`GET /v1/jobs/{job_id}/files/{相对路径}` 下载产物，响应头 `X-Content-SHA256` 可用于核对。`artifact://{job_id}/{相对路径}` 对应同一任务的文件下载路径。

## A 组输出与字段映射

| 产物 | 版本与用途 |
|---|---|
| `full-check.json` | `commit` 为基线提交；`artifacts` 引用全量实际图、发现和历史缓存。 |
| `baseline-full/actual-graph.json` | BuildChecker 的实际边，按 `main.o`、`helper.o` 投影到 `baseline-cache.json` 的 `actual`。 |
| `incremental-check.json` | `commit` 为目标提交；`data` 含当前发现、变化以及刷新和复用目标。 |
| `incremental-report.json` | 增量检测原始结果；`findings` 为当前发现，`added` 和 `resolved` 描述变化。 |
| `target-full/findings.json` | 目标提交全量对照；与增量对象目标的发现集合比较。 |

阶段封装携带 `schema_version`、`job_id`、`trace_id`、`kind`、`commit`、`status`、`data` 和带 SHA256 的 `artifacts`。修复阶段读取当前增量报告并校验哈希、版本和提交；教学 `patch()` 从当前发现中选择 `MISSING`。正式 E2 交接所需的 `configuration_id`、finding 标识和声明位置需按双方契约准备。

## 错误与重试

相同幂等键和相同请求返回同一任务；同键不同请求返回 `409 IDEMPOTENCY_CONFLICT`。参数错误返回 400，任务不存在或文件不可读取返回 404，任务结果尚未生成返回 409。检查终态的 `error` 与阶段日志；失败后使用新幂等键重试。服务重启时，进行中的任务标记为 `SERVER_RESTARTED`。`STALE_REPORT` 表示报告提交与目标不一致，应重新生成目标版本报告；哈希不符应重新取得产物。

## 样例证据

[服务器归档](../../evidence/e11-e12/server-20261115/results.tar.gz)中，`work/e11-a/` 保存 E11-A 图、封装报告和日志，`work/e11-a-body/` 保存函数体修改后的复用结果，`work/e12-aliyun/` 保存 E12 样例五阶段结果。输入与样例 Git bundle 位于 `data/integration-sample/` 和 `work/integration-sample.bundle`。具体 SHA、任务编号和结果见[个人报告](REPORT-241880099.md)。
