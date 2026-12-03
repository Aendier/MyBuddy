# 0009 开话题和评论的发送身份

状态 Accepted  
日期 2026-12-01

MyBuddyChannel 的工单话题由 Buddy 机器人创建。所有话题内评论由已授权的钉钉田志账号发布，按原登记的话题 ID 回复并 @该频道的黄征。工单的进度、反馈、调整、阻塞和验收图都进同一个话题。

2026-12-01 使用 DWS 对 SLG-29457 的既有话题做了预检。机器人身份的 Thread 回复参数被拒绝。田志是 MyBuddyChannel 的群主，使用个人身份、正确的话题 ID 和黄征的频道成员 ID 通过了预检。预检没有发布消息。

在 DWS 中先用 profile list 核对田志身份，回复时显式指定该身份。使用 chat thread reply 时，将已登记的 openConvThreadId 传给 --conversation-id，用 --at-open-dingtalk-ids 和正文中的对应占位符实际 @黄征。发送后读取该话题的回复核验。如果发送结果不明，先查询返回的 openTaskId 和话题历史。

本决定调整 0006 的发送身份，也为 0008 的一单一话题规则指定了评论账号。
