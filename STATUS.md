# MyBuddy 项目状态

## 目标

维护 TheWar UI 工单的拼接、验收和反馈记录。开工前按 [AGENTS.md](AGENTS.md) 登记工单和占用范围。

## 已定

- [在原工单话题内嵌图片并验证下载](docs/adr/0015-send-images-in-ticket-thread-markdown.md)
- [竞品对标与对比图交付规则（同分辨率、同位置）](docs/adr/0014-analyze-competitor-ui-before-implementation.md)
- [通用 Tip 仅制作内容预制体](docs/adr/0013-use-shared-tip-container.md)
- [两个独立 Unity 工程与手动指派](docs/adr/0012-use-two-unity-worktrees-with-manual-assignment.md)
- [先确认 UI 效果，再由负责人进游戏验收](docs/adr/0011-review-visuals-before-runtime-acceptance.md)
- [按工单拆分状态文件](docs/adr/0010-store-state-per-ticket.md)
- [一单一话题与 Agent 并行登记](docs/adr/0008-ticket-threads-and-agent-status.md)
- [Buddy 开话题，田志在原话题下评论并 @黄征](docs/adr/0009-use-tianzhi-for-ticket-thread-comments.md)
- [沿用通用图标按钮尺寸及现有文字材质](docs/adr/0007-use-standard-icon-buttons-and-existing-font-materials.md)
- [工单通知只发 MyBuddyChannel](docs/adr/0006-notify-mybuddy-channel-only.md)
- [优先复用 UI 资源并沿用全局统一样式](docs/adr/0005-reuse-ui-assets-and-shared-components.md)
- [在指定的 Unity 工程内切换工单分支](docs/adr/0004-use-user-specified-unity-project.md)
- [保留预制体结构与引用](docs/adr/0003-preserve-prefab-structure-and-references.md)
- [UI 工单处理与分支规则](docs/adr/0002-ui-ticket-branching.md)

## 现状

- [SLG-29457 竞技场切磋列表](state/SLG-29457.md) 已交付，待游戏内验收。
- [SLG-29456 竞技场 URaceCounter](state/SLG-29456.md) 已按 750×1334 基准收紧 Tip 的屏幕占比，提交 ffcc3dc5905。三种分辨率已在 Unity 验证，对比图已在原话题核验下载，待竞技场入口接入。
- 项目人员见 [UI-Team.md](UI-Team.md)，实时占用通过 [agent-status.py](agent-status.py) 的 list 命令查看。

## 并行试点

- Unity 工程 A 为 `D:/Project/UnityProject/slg_gz_client_branch/MyBuddy-UI-A/project`。
- Unity 工程 B 为 `D:/Project/UnityProject/slg_gz_client_branch/MyBuddy-UI-B/project`。
- 用户手动指派工单。每个 Agent 使用一个工作树，Editor 按需打开。开工前通过登记工具核实该目录的占用。
- 试点基线 `8ba7183d325` 的项目版本为 `2022.3.62f2c1`。在已检查的本机安装目录中未找到此版本，首次导入与截图待验证。

## 下一步

首批按 2026-12-02 的 Teambition 1.3.530 竞技场拼接单分配。

- Agent 1 接 [SLG-29454 布阵界面](state/SLG-29454.md)，使用干净的 MyBuddy-UI-B 独立开发。
- Agent 2 接 [SLG-29497 物品气泡](state/SLG-29497.md)，在 MyBuddy-UI-A 先核对共享影响和本地改动。切分支预检受 Guide.spriteatlas 本地改动阻塞。
- [SLG-29460 ArenaMain3V3Team](https://www.teambition.com/task/6b00f442b6ba92e96613ffb3)和[SLG-29492 UIWidgetStageStart](https://www.teambition.com/task/6b00f462df34cfe7efa554c7)等待策划明确改动范围。
