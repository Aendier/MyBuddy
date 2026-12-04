# 0008 工单话题和 Agent 并行登记

状态 `Accepted`  
日期 2026-12-01

每张工单在 MyBuddyChannel 使用一个话题。由 Buddy 机器人开话题并 @频道成员黄征。之后进度、问题、反馈、修订及验收图都在同一话题的评论中更新，并 @黄征。后续修改继续使用已确认的话题 ID。此决定扩展 [0006 工单通知只发 MyBuddyChannel](0006-notify-mybuddy-channel-only.md) 的发送方式。

开话题时 @黄征这一条，已由 [0021 工单话题的正文格式](0021-format-channel-messages.md) 调整。开帖不再 @黄征。评论仍然 @黄征。

所有 Agent 共用 [agent-status.py](../../agent-status.py)。登记现按工单归档，见 [0010 按工单拆分状态文件](0010-store-state-per-ticket.md)。开话题、切分支或改资产前登记。按工单号和实际路径检测冲突，操作同一个 Unity 工程及 Git 检出目录时占用仓库根目录。步骤变化立即更新，结束或交接时释放占用。话题 ID 留在工单记录中。登记久未更新时，核对上个会话和工程现场再释放。

已核实 MyBuddyChannel 的 Buddy 机器人发出的消息包含真实话题 ID，黄征在该频道。当前 DWS 的机器人模式只支持群引用回复，话题评论需要个人账号。评论改用田志账号，见 [0009 开话题和评论的发送身份](0009-use-tianzhi-for-ticket-thread-comments.md)。SLG-29457 后续沿用频道里包含提交 `aa6a80857a9` 和三图对比的 Buddy 话题。
