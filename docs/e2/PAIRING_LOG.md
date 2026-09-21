# A06 / B06 配对组交接记录

## 2026-09-21：B06 请求 MISSING 报告样例

- B06 仓库：`https://github.com/smwy-cj/DevOps-Pro`
- B06 请求：一条包含被测仓库、完整 commit SHA、构建配置、target、dependency、Makefile 路径与位置、判断依据、报告 URI 和读取方法的 MISSING finding，用于编写 REPAIR 请求及成功/拒绝样例。
- A06 决定：提供真实可复现的人工基线；在 BuildChecker 尚未实现时使用 `INSTRUCTOR_ORACLE` 来源。

### A06 交付

- Fixture commit：`f104b5bc7f4044a119d1b46aab5d64e70cf89de8`
- Finding：`main.o` 缺少 `config.h`
- 报告版本：`e2-missing-report-v2`
- 报告 URI：`https://gitee.com/yuisawe/nju-devops-2026-a06/raw/e2-missing-report-v2/contracts/examples/interop/a06-b06/missing-report.json`
- 读取方法：匿名 HTTPS GET；UTF-8 解码；虽然 HTTP 头为 `text/plain; charset=utf-8`，正文按 JSON 解析。
- 行为证据：修改 `config.h` 后增量构建仍输出 1；相同源码 clean build 输出 2。

### 待 B06 返回

1. REPAIR 请求样例及其 Schema；
2. 修复成功响应，包含 Patch、构建、功能验证和重检结果；
3. 至少三个拒绝样例：REDUNDANT finding、commit 不匹配、configuration 不匹配；
4. B06 是否接受上述 URI 和读取方法。
