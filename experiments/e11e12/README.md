# A06 E11–E12 的受维护 C/Make 接入项目

`dependency-counter/` 从本组已有 `fixtures/md-rd` 的头文件依赖案例整理而来，加入 helper 对象以符合 E8–E10 的受限接口。王自宽在本组实际仓库中维护普通函数体修改、头文件引用修改两类真实 Git 提交；运行时使用这些完整提交 SHA 和 `project_subdir`，不使用 prepare 生成的内层样例提交。

这是小型教学 C 项目，不是外部生产项目。`main.o` 有意漏写 config.h，并冗余声明 unused.h；后续引入 extra.h 时应增加一条 MD。修复在独立克隆中进行，原 Git 提交保持不变。

固定样例和此项目分别验收；本目录记录数据来源，完整运行清单随个人报告归档。
