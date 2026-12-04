"""Track MyBuddy ticket ownership and shared Unity workspaces."""

import argparse
from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

if os.name == "nt":
    import msvcrt
else:
    import fcntl

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "state"
LOCK = ROOT / ".agent-status.lock"
RULE_PATHS = ["AGENTS.md", "CONTEXT.md", "STATUS.md", "docs/adr"]
ENTRY_FILES = ["AGENTS.md", "CONTEXT.md", "STATUS.md"]


class RegistryError(Exception):
    pass


@contextmanager
def locked():
    # Keep a separate lock file so the lock survives replacement of a ticket file.
    with LOCK.open("a+b") as handle:
        if os.name == "nt":
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


TICKET_FILE = re.compile(r"[A-Z][A-Z0-9]*-\d+\.md")
METADATA = re.compile(r"\A#[^\n]*\n\n<!-- agent-status\n(.*?)\n-->\n", re.DOTALL)
DETAILS = "\n<!-- ticket-details -->\n"
STATUS_LABELS = {
    "working": "处理中",
    "waiting": "等待中",
    "blocked": "有阻塞",
    "handoff": "待接手",
    "done": "已完成",
}


def read_ticket(path):
    text = path.read_text(encoding="utf-8")
    metadata = METADATA.match(text)
    if not metadata:
        raise RegistryError(f"{path.name} 缺少登记信息。")
    try:
        record = json.loads(metadata[1])
        if not isinstance(record, dict) or not {"agent", "status", "resources", "updated_at"} <= record.keys():
            raise ValueError("缺少登记字段")
    except ValueError as error:
        raise RegistryError(f"{path.name} 的登记信息无效（{error}）") from error
    return record, text.partition(DETAILS)[2]


def read_records():
    if not STATE.is_dir():
        raise RegistryError("找不到 state 目录。")
    return {
        path.stem: read_ticket(path)[0]
        for path in sorted(STATE.glob("*.md"))
        if TICKET_FILE.fullmatch(path.name)
    }


def render_ticket(ticket, record, details):
    title = record.get("title")
    heading = f"{ticket} {title}" if title else ticket
    metadata = json.dumps(record, ensure_ascii=False, indent=2).replace(">", r"\u003e")
    lines = [
        f"# {heading}", "", "<!-- agent-status", metadata, "-->", "",
        "## 当前状态", "",
        f"- 状态为{STATUS_LABELS.get(record['status'], record['status'])}",
        f"- 处理 Agent 为 {record.get('agent') or '空闲'}",
        f"- 更新于 {record['updated_at']}",
    ]
    for field, label in (("branch", "分支"), ("thread_id", "钉钉话题 ID"), ("last_agent", "上次处理 Agent")):
        value = record.get(field)
        if value:
            lines.append(f"- {label}为 {value}")
    rules_commit = record.get("rules_commit")
    if rules_commit:
        lines.append(f"- 已读规则提交为 {rules_commit}")
    if record["resources"]:
        lines.append("- 当前占用路径")
        lines.extend(f"  - {path}" for path in record["resources"])
    note = record.get("note")
    if note:
        lines.extend(["", "## 最近进展", "", note.replace(DETAILS, "\n&lt;!-- ticket-details -->\n")])
    text = "\n".join(lines) + "\n"
    return text + DETAILS + details


def write_ticket(ticket, record, details):
    target = STATE / f"{ticket}.md"
    text = render_ticket(ticket, record, details)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=STATE, delete=False
    ) as output:
        temporary = Path(output.name)
        try:
            output.write(text)
            output.flush()
            os.fsync(output.fileno())
        except Exception:
            output.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        for attempt in range(5):
            try:
                os.replace(temporary, target)
                break
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.1)
    finally:
        temporary.unlink(missing_ok=True)


def save_ticket(ticket, record):
    path = STATE / f"{ticket}.md"
    details = read_ticket(path)[1] if path.exists() else ""
    write_ticket(ticket, record, details)


def ticket_id(value):
    value = value.upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9]*-\d+", value):
        raise argparse.ArgumentTypeError("请使用工单编号，例如 SLG-29457。")
    return value


def resource_path(value):
    path = Path(value)
    if not path.is_absolute():
        raise argparse.ArgumentTypeError("占用范围必须使用绝对路径。")
    return os.path.normcase(str(path.resolve()))


def configured_base():
    config = ROOT / "local" / "machine.json"
    if not config.is_file():
        return None
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError) as error:
        raise RegistryError(f"本机登记 local/machine.json 无法读取（{error}）。") from error
    protected = []
    for key in ("template", "base"):
        raw = data.get(key)
        if not raw:
            continue
        path = Path(raw)
        if not path.is_absolute():
            raise RegistryError(f"本机登记的 {key} 必须是绝对路径。")
        if not path.exists():
            raise RegistryError(f"本机登记的 {key} 不存在：{path}")
        protected.append(os.path.normcase(str(path.resolve())))
    return protected


def reject_main_checkout(resources):
    protected = configured_base()
    if not protected:
        return
    for path in resources:
        if os.path.normcase(path) in protected:
            raise RegistryError(
                f"{path} 是复制模板或主干检出。请改用 ensure-slot.py acquire --create 分配的工单工程。"
            )


def overlaps(first, second):
    try:
        return os.path.commonpath([first, second]) in (first, second)
    except ValueError:
        return False


def check_conflicts(records, ticket, resources):
    for other, record in records.items():
        if other == ticket or record.get("agent") is None:
            continue
        for path in resources:
            for occupied in record["resources"]:
                if overlaps(path, occupied):
                    raise RegistryError(
                        f"{path} 与 {other} 的 {occupied} 冲突。"
                        f"登记 Agent {record['agent']}，状态 {record['status']}，"
                        f"更新时间 {record['updated_at']}。"
                    )


def git_text(args):
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise RegistryError(detail or f"git {' '.join(args)} 失败")
    return result.stdout.strip()


def aligned_head():
    git_text(["fetch", "origin", "main"])
    head = git_text(["rev-parse", "HEAD"])
    origin = git_text(["rev-parse", "origin/main"])
    if head != origin:
        raise RegistryError("协调仓库与 origin/main 不一致。先执行 git pull --ff-only，再检查规则。")
    dirty = git_text(["status", "--porcelain", "--", *RULE_PATHS])
    if dirty:
        raise RegistryError("规则文件有未提交改动。先提交并推送，再检查规则。")
    return head


def rules_check(ticket):
    head = aligned_head()
    with locked():
        record = read_records().get(ticket) or {}
        previous = record.get("rules_commit")
    if not previous:
        return {
            "action": "read_entries",
            "commit": head,
            "read": ENTRY_FILES,
        }
    if previous == head:
        return {"action": "none", "commit": head}
    diff = git_text(["diff", previous, head, "--", *RULE_PATHS])
    if not diff:
        return {"action": "none", "commit": head}
    return {"action": "read_diff", "from": previous, "to": head, "diff": diff}


def accept_rules_commit(record, claimed):
    if not claimed:
        return
    head = aligned_head()
    if claimed != head:
        raise RegistryError(f"--rules-commit 必须是当前 origin/main {head}。")
    record["rules_commit"] = head


def apply(args, records):
    record = records.get(args.ticket)
    if args.action == "release-stale":
        if (
            not record
            or record.get("agent") != args.expected_agent
            or record["updated_at"] != args.expected_updated_at
        ):
            raise RegistryError("登记已变化，请重新核对持有人和更新时间。")
        record.update(
            last_agent=record["agent"],
            released_by=args.agent,
            agent=None,
            resources=[],
            status="handoff",
            note=args.note,
            updated_at=datetime.now().astimezone().isoformat(timespec="microseconds"),
        )
        return record

    if args.action == "claim":
        if record and record.get("agent") not in (None, args.agent):
            raise RegistryError(
                f"{args.ticket} 已由 {record['agent']} 登记，状态 {record['status']}，"
                f"更新时间 {record['updated_at']}。"
            )
        resources = list(dict.fromkeys([*(record or {}).get("resources", []), *args.resource]))
        if not resources:
            raise RegistryError("首次登记请使用 --resource 写明工程或文件的绝对路径。")
        reject_main_checkout(resources)
        check_conflicts(records, args.ticket, resources)
        if record is None:
            record = records[args.ticket] = {}
        record.update(agent=args.agent, resources=resources, status="working")
        if not args.rules_commit:
            raise RegistryError("claim 前先运行 rules-check。读完要求的内容后，把打印的 commit 传给 --rules-commit。")
        accept_rules_commit(record, args.rules_commit)
    else:
        if not record or record.get("agent") != args.agent:
            raise RegistryError(f"Agent {args.agent} 未持有 {args.ticket} 的登记。")
        if args.action == "finish":
            record.update(last_agent=args.agent, agent=None, resources=[], status=args.status)
        else:
            if args.status:
                record["status"] = args.status
            if args.resource:
                resources = list(dict.fromkeys([*record["resources"], *args.resource]))
                reject_main_checkout(resources)
                check_conflicts(records, args.ticket, resources)
                record["resources"] = resources
            if args.thread_id:
                saved_thread = record.get("thread_id")
                if saved_thread and saved_thread != args.thread_id:
                    raise RegistryError(f"{args.ticket} 已登记话题 {saved_thread}。")
                record["thread_id"] = args.thread_id
            if args.rules_commit:
                accept_rules_commit(record, args.rules_commit)
    if args.branch is not None:
        record["branch"] = args.branch
    if args.note is not None:
        record["note"] = args.note
    record["updated_at"] = datetime.now().astimezone().isoformat(timespec="microseconds")
    return record


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="action", required=True)
    subcommands.add_parser("list")
    rules = subcommands.add_parser("rules-check", help="比较本工单已读规则提交和 origin/main")
    rules.add_argument("ticket", type=ticket_id)
    stale = subcommands.add_parser("release-stale", help="释放已核实停止的会话登记")
    stale.add_argument("ticket", type=ticket_id)
    stale.add_argument("--agent", required=True, help="当前接手 Agent 的会话 ID")
    stale.add_argument("--expected-agent", required=True, help="当前登记的旧会话 ID")
    stale.add_argument("--expected-updated-at", required=True, help="当前登记的更新时间")
    stale.add_argument("--note", required=True, help="停止及现场核对结果")
    for name in ("claim", "update", "finish"):
        command = subcommands.add_parser(name)
        command.add_argument("ticket", type=ticket_id)
        command.add_argument("--agent", required=True)
        command.add_argument("--note", required=name in ("claim", "finish"))
        command.add_argument("--branch")
        if name != "finish":
            command.add_argument("--rules-commit", help="rules-check 打印的 origin/main 提交")
        if name != "finish":
            command.add_argument("--resource", type=resource_path, action="append", default=[])
        if name == "update":
            command.add_argument("--status", choices=("working", "waiting", "blocked"))
            command.add_argument("--thread-id")
        if name == "finish":
            command.add_argument("--status", choices=("done", "blocked", "handoff"), required=True)
    return parser.parse_args()


def main():
    args = arguments()
    try:
        if args.action == "rules-check":
            result = rules_check(args.ticket)
        else:
            with locked():
                records = read_records()
                if args.action == "list":
                    result = {"tickets": records}
                else:
                    result = {args.ticket: apply(args, records)}
                    save_ticket(args.ticket, records[args.ticket])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (RegistryError, OSError, ValueError, KeyError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

