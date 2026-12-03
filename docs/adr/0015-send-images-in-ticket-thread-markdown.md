# 0015 在原工单话题内嵌图片并验证下载

状态 Accepted  
日期 2026-12-02

MyBuddyChannel 工单图由田志在原话题评论发送，正文用 Markdown 引用当前工作目录内的相对图片路径。DWS 在发送时将本地图转成钉钉媒体引用。2026-12-02，SLG-29456 的文件附件模式返回 `52600103 Failed to invoke HSF service`，同一话题的 Markdown 内嵌模式成功发送两张图。回下载的两张图均与源文件的 SHA-256 一致。

## 执行步骤

1. 通过工单页和 DWS 核对原话题、所属频道、发送身份和 @成员。确认本地图片可读。
2. 用同一条 Markdown 评论写说明和图片。首次使用或命令行为变化时，通过 `--dry-run` 核对 `imageCount`、目标话题和消息类型。
3. 发送后用 `openTaskId` 查询状态，再用频道 ID 和话题 ID 读回评论。核对 `messageId`、发送人、@成员和 `resourceRefs` 的图片数量。
4. 使用 `resourceRefs[].download.arguments` 中的实际参数调用 `dws chat +messages-resource-download`。确认可下载并打开。源文件需要原样交付时，对比 SHA-256。发送状态未明时复查同一任务和话题。
5. 在 `state/工单号.md` 记录已核实的消息 ID 和图片位置。发送失败时记录错误和待发文件。

PowerShell 示例使用已登记的话题、频道和成员 ID。为同一条待发评论保留相同的幂等键。

```powershell
$body = @"
<@$memberOpenId> 返修图，供视觉确认。

![改前、改后和竞品对比](./outputs/comparison.png)
"@
$sent = dws chat thread reply --conversation-id $threadId --at-open-dingtalk-ids $memberOpenId --content $body --idempotency-key $sendKey --format json | ConvertFrom-Json
if (-not $sent.ok) { throw "图片评论未提交" }
$sendTaskId = $sent.data.result.openTaskId
dws chat message query-send-status --open-task-id $sendTaskId --format json
dws chat thread list-replies --conversation-id $channelId --topic-id $threadId --format json
```

本决定补充 [0009 开话题和评论的发送身份](0009-use-tianzhi-for-ticket-thread-comments.md)。
