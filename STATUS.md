# MyBuddy 项目状态

## 目标

维护 TheWar UI 工单的拼接、验收和反馈记录。开工前按 [AGENTS.md](AGENTS.md) 登记工单和占用范围。

## 已定

- [复制工单工程前，把复制模板重置到最新 trunk](docs/adr/0022-refresh-copy-template-before-duplicating.md)
- [工单话题按固定版式书写](docs/adr/0021-format-channel-messages.md)
- [分发前更新仓库并读新规则，规则当轮主动写入](docs/adr/0020-pull-rules-before-dispatch-and-record-them.md)
- [工单修改反馈只作参考，实现以效果图为准](docs/adr/0019-follow-effect-images-over-ai-feedback.md)
- [协调仓库保存共享事实，本机路径留在本机](docs/adr/0017-share-rules-in-git-keep-paths-local.md)
- [用已读提交的差异判断新规则](docs/adr/0018-detect-new-rules-by-commit-diff.md)

- [在原工单话题内嵌图片并验证下载](docs/adr/0015-send-images-in-ticket-thread-markdown.md)
- [竞品对标与对比图交付规则（统一画布分辨率并保留原始像素）](docs/adr/0014-analyze-competitor-ui-before-implementation.md)
- [通用 Tip 仅制作内容预制体](docs/adr/0013-use-shared-tip-container.md)
- [按设备登记 Unity 工作树，需要时再增加](docs/adr/0016-allocate-local-unity-worktrees.md)
- [两个独立 Unity 工程与手动指派](docs/adr/0012-use-two-unity-worktrees-with-manual-assignment.md)（已替代）
- [先确认 UI 效果，再由负责人进游戏验收](docs/adr/0011-review-visuals-before-runtime-acceptance.md)
- [按工单拆分状态文件](docs/adr/0010-store-state-per-ticket.md)
- [一单一话题与 Agent 并行登记](docs/adr/0008-ticket-threads-and-agent-status.md)
- [Buddy 机器人与频道参数、田志的话题回复方式](docs/adr/0009-use-tianzhi-for-ticket-thread-comments.md)
- [沿用通用图标按钮尺寸及现有文字材质](docs/adr/0007-use-standard-icon-buttons-and-existing-font-materials.md)
- [工单通知只发 MyBuddyChannel](docs/adr/0006-notify-mybuddy-channel-only.md)
- [优先复用 UI 资源并沿用全局统一样式](docs/adr/0005-reuse-ui-assets-and-shared-components.md)
- [在指定的 Unity 工程内切换工单分支](docs/adr/0004-use-user-specified-unity-project.md)
- [保留预制体结构与引用](docs/adr/0003-preserve-prefab-structure-and-references.md)
- [UI 工单处理与分支规则](docs/adr/0002-ui-ticket-branching.md)

## 现状

- 2026-12-03 已用 Teambition 核对。项目为 `67526ee979ab2b2290c7c36b`。
- [SLG-29457 竞技场切磋列表](state/SLG-29457.md) 在 Teambition 为已完成，迭代 1.3.520。本地记录仍待游戏内验收。父单 [SLG-29422](https://www.teambition.com/task/6b00f4215e23f3b1ebb44581) 也已完成。
- [SLG-29456 竞技场 URaceCounter](state/SLG-29456.md) 本地已交付到 ffcc3dc5905。Teambition 拼接单仍是 1.3.530、待处理，执行人黄征。父单 [SLG-29421](https://www.teambition.com/task/6b00f420868afe267b28c0e3) 在 1.3.540，状态为策划文档完成，执行人梅万里。
- 项目人员见 [UI-Team.md](UI-Team.md)，实时占用通过 [agent-status.py](agent-status.py) 的 list 命令查看。

## 本机工程

- 每台电脑的主干检出和工单工程目录写在不提交的 `local/machine.json`。共享文档不记录这些绝对路径。
- 工单工程按需增加，目录名可以使用已有的 `MyBuddy-UI-A`、`MyBuddy-UI-B`，或新建 `MyBuddy-UI-` 加序号。

## 下一步

2026-12-03 先搭建多设备、多处理会话的协调方式。下面这些工单先不开工。

- 布阵父单 [SLG-29420](https://www.teambition.com/task/6b00f41f2602cbf7ef4863e4) 在 1.3.540，状态为策划文档完成，执行人梅万里。拼接子单 [SLG-29454](state/SLG-29454.md) 用户确认已经完成，不再处理。UI 子单 SLG-29453 执行人杨清辉。前端子单 SLG-36458 执行人申志军。
- 物品气泡拼接单 [SLG-29497](state/SLG-29497.md) 先不开工。它在 1.3.530、待处理，执行人黄征。父单 [SLG-29472](https://www.teambition.com/task/6b00f452cdf77a66835daf12) 在 1.3.540，策划文档完成。
- [SLG-29456](state/SLG-29456.md) 不重新占用工作树。本地交付保留，Teambition 仍待处理，等程序接入竞技场入口。
- [SLG-29457](state/SLG-29457.md) 不占用工程。Teambition 已完成，本地仍保留游戏内验收事项。
- [SLG-29460](https://www.teambition.com/task/6b00f442b6ba92e96613ffb3) 的父单 [SLG-29423](https://www.teambition.com/task/6b00f421926b02d0982ad3e5) 和 [SLG-29492](https://www.teambition.com/task/6b00f462df34cfe7efa554c7) 的父单 [SLG-29469](https://www.teambition.com/task/6b00f450cc13bd59f278623a) 备注都是「问策划」。两张拼接单虽在 1.3.530 且待处理，范围明确前不改预制体。

开工时在本机登记里找主干检出。主干检出不存在时停止，不克隆客户端。
