## Summary

为 A06 王自宽的 EChecker 职责接通动态基线、增量对照及当前 MD-only 交接。保留原 E8–E10，新增实际仓库子项目适配及 SSH 转发 API 验证。

```text
BuildChecker 动态图 → EChecker 历史缓存 → 目标增量/全量对照
  → 校验 SHA、提交和任务身份 → 当前 MD-only → 补丁 → 动态复验
```

## Evidence

- **Before:** 真实 C2 存在 main.o→config.h、helper.o→extra.h 两项 MD 和一项 RD。
  **After:** 修复副本的五项验证 accepted=true，最终动态检测 MD=0、RD=1。
- 实测源码 `e23b406c3bd99a0e1dc2850acda73c78db81979c`：23 项 E11 测试、20 项 E8 回归、6 条端到端链路、8 项拒绝场景通过；个人报告及原始证据位于 submission/e11-e12。
- API `job-fde36c745a2b4ea6aa01332a1f063468` 通过 SSH 转发完成幂等、冲突、轮询与16个文件哈希核对；实际服务重启后 job/trace 不变。此为个人客户端验证，B06 双方签收未执行；服务器运行未记为平台 CI。

## Merge Danger

**Door:** two-way

本次新增教学集成文件，可回退个人提交；未改 main 或原 E7/E8–E10。

**Blast Radius:** teaching

受限双 C 源文件、显式 Make 规则；API 使用有 Docker socket 权限的个人实验环境，并仅映射回环端口。部署或扩展通用项目时需复核这些约束。
