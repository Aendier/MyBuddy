# 0006 工单通知只发 MyBuddyChannel

状态 `Accepted`  
日期 2026-12-01

所有工单通知发到 MyBuddyChannel。开话题由 Buddy 机器人，话题评论由田志账号。发送身份的调整见 [0009 开话题和评论的发送身份](0009-use-tianzhi-for-ticket-thread-comments.md)。完工时附改前、改后和竞品效果图。

本决定替代 [0002 UI 工单处理与分支规则](0002-ui-ticket-branching.md) 中的通知范围。发送后回查频道，核对发送者和图片或附件。图片发送失败时，注明实际问题。

现有 Buddy Webhook 发图时，先从临时上传结果读取并检查实际的 HTTPS 图片地址，再填入消息的 Markdown 图片。若地址为空或为 undefined，修正取值后再发送。回查发送者和媒体 ID，必要时从频道下载图片与原图核对。
