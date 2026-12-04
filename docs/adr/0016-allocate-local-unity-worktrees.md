# 按设备登记 Unity 工作树，需要时再增加

- 状态：Accepted
- 日期：2026-12-03

工单使用的 Unity 目录不再写死在共享文档里。MyBuddy-UI-A、MyBuddy-UI-B 以及它们的绝对路径只属于当时那台电脑。换设备后这些目录可以不存在。

每台电脑在本仓库的 `local/machine.json` 登记 `base`、`slots_dir` 和 `machine`，这份文件不提交。`base` 是该电脑上客户端仓库的 Git 根目录，只作为拉取主干和创建工作树的来源。`slots_dir` 是工单工作树的存放目录，放在客户端仓库外面。`machine` 是这台电脑的机器码，开帖时原样使用。换到一台没有该文件的电脑时，按 [machine.example.json](../../local/machine.example.json) 写上这台电脑的路径和机器码后再开工。路径不存在时停止，不克隆客户端。没有机器码时可以分配工作树，但不能发开帖。

并行数量不固定。一张需要切分支或打开 Unity 的工单使用一个工作树，同一时间由一个处理 Agent 占用。`slots_dir` 里已有的 `MyBuddy-UI-A`、`MyBuddy-UI-B` 和 `MyBuddy-UI-` 加序号都会被识别。工作树干净、分支没有未推送提交、且没有被其他工单占用时直接复用。否则用 [ensure-slot.py](../../ensure-slot.py) 的 `acquire --create` 从远端主干再建一个，新目录使用两位序号。`base` 要填这些工作树所属的主仓库根目录。工单分支仍在分到的工作树里创建。登记占用时写工作树根目录，不写主干检出。

本决定替代 [0012 两个独立 Unity 工程与手动指派](0012-use-two-unity-worktrees-with-manual-assignment.md) 里的固定双工程。工单仍由用户手动指派。它也替代 [0004 在指定的 Unity 工程内切换工单分支](0004-use-user-specified-unity-project.md) 里「每次新增工作树都要单独确认」这一条。0004 的其余要求继续有效，包括在分配到的目录内修改，以及切换前保留已有改动。
