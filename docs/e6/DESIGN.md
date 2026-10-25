# E06 检测方案

## 问题与约束

E5 已保存构建原始记录。E06 需要把进程归属、项目路径过滤和声明依赖比较落实为可执行程序，产生可定位到原始记录的检测结果。

教学范围为单个 GNU Make 进程、每个 recipe 任务一个最终输出。实际依赖按成功只读打开项目内文件建模。递归 Make、多输出任务、符号链接与数字目录描述符相对路径由检测器返回明确状态；RD 结论对应当前构建配置。

## 方案比较

| 方案 | 处理方式 | 本轮成本 |
|---|---|---|
| mkcheck 研究实现 | ptrace 收集文件和进程图，结合构建实验检查规则 | 涉及 C++、Clang 和研究工具环境接入 |
| 课程 A 轨道实现 | strace 按进程留日志，Make -p 导出声明，Python 生成图和差集 | 复用现有 E4 工具链和 E5 样例 |
| 自行重写分析器 | 重新实现 trace、进程树和 Make 数据库解析 | 需重新处理进程归属与解析边界 |

## 选择理由

采用课程 A 轨道参考实现，保留 E4 镜像环境与服务结构。按原始字节导入分析器、参考测试和修复前后校验脚本，记录包与文件哈希；本轮实现 CLI 接入和 E06 专用运行入口。

GitHub 参考：[nandor/mkcheck](https://github.com/nandor/mkcheck)；作者论文：[Detecting Incorrect Build Rules](https://www.cl.cam.ac.uk/~acr31/pubs/licker-buildrules.pdf)。课程实现与 mkcheck 均从运行中的文件、进程关系提取构建信息，本轮使用课程的 strace 路线。

## 模块与数据流

```text
run_e6.py
  → 从原始 fixture 创建独立副本；fixed 模式只替换 Makefile 依赖
  → Docker 使用固定镜像 ID，输入只读挂载，输出单独挂载
  → CLI full-check
  → full_check：复制输入、计算哈希、make clean、strace + make -p
  → execution_graph：进程树归属、fork 时目录继承、项目内读写路径
  → declaration_graph：Make Files 区域、phony 展开和 order-only 分离
  → analyze：实际与声明依赖做差集
  → 图、进程记录、findings.json
```

Make 直接子进程代表一个 recipe 任务，后代进程中的读取和最终输出归入同一任务。因此 cc1 的头文件读取与 as 的目标文件写入能够合并到 main.o。

CLI 保留 version/smoke，新增 full-check。status=SUCCEEDED 表示 clean/build 与分析成功；配合 --fail-on-findings 时，成功检测到 MD/RD 返回 1，干净结果返回 0。系统失败使用 FAILED，超时使用 TIMED_OUT。

E06 的图与 findings.json 作为教学 CLI 产物独立保存。E2 异步 Job 接口作为后续服务集成的契约。

## 风险和演进

- 成功打开文件是依赖观测模型；支持范围以检测报告中的 scope 描述为准。
- before/after 均从固定原始 fixture 分别复制，保障输入文件集合一致，变化只来自 Makefile。
- 每次运行使用新的 work 目录，保留先前结果及失败日志。
- E7 继续加入重复运行、失败、超时和多输出场景的门禁，以及扩展测试与 CI。
