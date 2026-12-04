# 0009 开话题和评论的发送身份

状态 Accepted  
日期 2026-12-01

MyBuddyChannel 的工单话题由 Buddy 机器人创建。所有话题内评论由已授权的钉钉田志账号发布，按原登记的话题 ID 回复并 @该频道的黄征。工单的进度、反馈、调整、阻塞和验收图都进同一个话题。

2026-12-01 使用 DWS 对 SLG-29457 的既有话题做了预检。机器人身份的 Thread 回复参数被拒绝。田志是 MyBuddyChannel 的群主，使用个人身份、正确的话题 ID 和黄征的频道成员 ID 通过了预检。预检没有发布消息。

在 DWS 中先用 profile list 核对田志身份，回复时显式指定该身份。使用 chat thread reply 时，将已登记的 openConvThreadId 传给 --conversation-id，用 --at-open-dingtalk-ids 和正文中的对应占位符实际 @黄征。发送后读取该话题的回复核验。如果发送结果不明，先查询返回的 openTaskId 和话题历史。

本决定调整 0006 的发送身份，也为 0008 的一单一话题规则指定了评论账号。

## MyBuddyChannel 机器人参数

2026-12-03 已通过 DWS 核对频道机器人列表和 Buddy 已发的消息。

| 字段 | 值 | 用途 |
| --- | --- | --- |
| 频道名称 | `MyBuddyChannel` | 工单通知目标频道 |
| 机器人名称 | `Buddy` | 频道机器人列表中的名称 |
| `openConversationId` | `cidUMyk1YbCcZJPx2pe5ptwKQ==` | DWS 读取频道和核对话题时使用 |
| `openBotId` | `Gb6OO3F7vHmpccAZo13OQQ==` | 核对频道里安装的机器人 |
| `botOpenDingTalkId` | `DPgZHVLp2SqpUArfkhLuMNxQCII3K0bgy` | 核对频道消息中的 `senderId` |
| `robotCode` | `normal` | 群机器人列表返回值 |

开新话题使用 MyBuddyChannel 已配置的 Buddy Webhook。首次使用时按下方步骤配置本机凭据。已有话题按本页的田志账号流程回复。

直接用 `robotCode=normal` 调 DWS 开话题曾返回 `400004`（机器人模板不存在）。如果当前会话无法使用 Buddy 的发送入口，把待发内容和错误记入工单登记。

## 在 Windows 上配置 Buddy 发帖

每台处理电脑用运行 Agent 的 Windows 账号，在 MyBuddy 仓库根目录打开 PowerShell，执行 `powershell.exe -NoProfile -File .\buddy-channel.ps1 Setup`。从 **MyBuddyChannel → 机器人 → Buddy** 复制 Webhook 到本机遮蔽输入框。若启用了自定义关键词，在第二个遮蔽输入框录入该关键词。凭据由 Windows 为当前用户加密后保存在 `%LOCALAPPDATA%\MyBuddy\buddy-channel.json`，同一电脑的同一 Windows 账号下各 Agent 可以共用。换电脑或 Windows 账号时单独配置。

DWS 的 Webhook 发送命令接受 token，当前没有加签参数。若 Buddy 使用加签，需要能签名的受控发送入口。若配置了 IP 地址限制，发送端要在允许范围内。

接手工单时，先按工单号查询频道里的既有话题。需要开新话题时，准备标题和 UTF-8 Markdown 正文，核对黄征在频道的成员身份。按 [钉钉组织成员](../../UI-Team.md#钉钉组织成员) 查 Webhook 所需的组织 `userId`。2026-12-03 用田志账号查询黄征，频道已返回 `openDingTalkId`，组织 `userId` 暂未查到。此时可用田志在话题内按频道标识实际 @黄征。

开帖按 [0021 工单话题的正文格式](0021-format-channel-messages.md) 书写，调用 `Send` 时不传 `-MentionUserId`。话题评论仍 @黄征。

```powershell
powershell.exe -NoProfile -File .\buddy-channel.ps1 Check
powershell.exe -NoProfile -File .\buddy-channel.ps1 Preview -Title $title -MarkdownPath $bodyPath -MentionUserId $memberUserId
powershell.exe -NoProfile -File .\buddy-channel.ps1 Send -Title $title -MarkdownPath $bodyPath -MentionUserId $memberUserId
```

`Check` 检查本机是否能读取凭据以及 DWS 是否已安装。`Preview` 执行 DWS 的 dry-run，核对发送身份、标题和正文。用 `Send` 发送正式消息。发送后在频道读回消息，用上表的频道 ID 和 `senderId` 核对并登记 `openConvThreadId`。状态不明时先回查已有话题。
