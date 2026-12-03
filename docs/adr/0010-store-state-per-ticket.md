# 0010 按工单拆分状态文件

状态 Accepted  
日期 2026-12-01

每张已登记的工单使用一份 state/工单号.md，保存处理状态、分支、占用路径、话题、最近进展和交接事项。通过 [agent-status.py](../../agent-status.py) 查询和更新登记。工具在同一把锁内检查所有工单的占用，每次只更新目标工单的页面。

[STATUS.md](../../STATUS.md) 保留项目级摘要与工单链接。此决定更新 [0008](0008-ticket-threads-and-agent-status.md) 的存储位置。
