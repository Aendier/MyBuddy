"""Track MyBuddy ticket ownership and shared Unity workspaces."""

import argparse
from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import re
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
        check_conflicts(records, args.ticket, resources)
        if record is None:
            record = records[args.ticket] = {}
        record.update(agent=args.agent, resources=resources, status="working")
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
                check_conflicts(records, args.ticket, resources)
                record["resources"] = resources
            if args.thread_id:
                saved_thread = record.get("thread_id")
                if saved_thread and saved_thread != args.thread_id:
                    raise RegistryError(f"{args.ticket} 已登记话题 {saved_thread}。")
                record["thread_id"] = args.thread_id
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

