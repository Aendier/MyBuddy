# 用已读提交的差异判断新规则

处理会话开工前需要知道规则有没有变，但不能每次把全部规则重读一遍。工单登记保存上次读完规则时的提交 `rules_commit`。`rules-check` 只比较 `AGENTS.md`、`CONTEXT.md`、`STATUS.md` 和 `docs/adr/` 从那次提交到当前 `origin/main` 的差异。没有差异就开工。有差异只读变更。还没有 `rules_commit` 时读三份入口文件，不通读历史 ADR。
