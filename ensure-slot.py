"""Allocate a local Unity worktree for one MyBuddy ticket."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "local" / "machine.json"
SLOT_NAME = re.compile(r"MyBuddy-UI-(?:(\d+)|([A-Z]))$")


class SlotError(Exception):
    pass


def agent_status():
    spec = importlib.util.spec_from_file_location("agent_status", ROOT / "agent-status.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_config():
    if not CONFIG.is_file():
        raise SlotError(
            "缺少本机登记 local/machine.json。按 local/machine.example.json 写上这台电脑的 template、base 和 slots_dir。"
        )
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        template = Path(data["template"])
        base = Path(data.get("base") or data["template"])
        slots_dir = Path(data["slots_dir"])
    except (OSError, ValueError, KeyError) as error:
        raise SlotError(f"本机登记无法读取（{error}）。") from error
    if not template.is_absolute() or not base.is_absolute() or not slots_dir.is_absolute():
        raise SlotError("template、base 和 slots_dir 必须是绝对路径。")
    return template, base, slots_dir


def git(args, cwd):
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise SlotError(detail or f"git {' '.join(args)} 失败")
    return result.stdout.strip()


def require_base(base):
    if not base.exists():
        raise SlotError(f"主干检出不存在：{base}。不克隆客户端。")
    toplevel = Path(git(["rev-parse", "--show-toplevel"], base)).resolve()
    if os.path.normcase(str(toplevel)) != os.path.normcase(str(base.resolve())):
        raise SlotError(f"base 不是 Git 根目录，实际根目录是 {toplevel}。")
    return toplevel


def occupied_paths(status):
    paths = []
    for record in status.read_records().values():
        if record.get("agent"):
            paths.extend(record.get("resources") or [])
    return paths


def slot_dirs(slots_dir):
    if not slots_dir.is_dir():
        return []
    found = []
    for child in slots_dir.iterdir():
        match = SLOT_NAME.fullmatch(child.name)
        if match and child.is_dir():
            if match.group(1):
                order = (1, int(match.group(1)))
            else:
                order = (0, match.group(2))
            found.append((order, child))
    return [path for _, path in sorted(found, key=lambda item: item[0])]


def is_slot_repo(path):
    try:
        toplevel = Path(git(["rev-parse", "--show-toplevel"], path)).resolve()
    except SlotError:
        return False
    return os.path.normcase(str(toplevel)) == os.path.normcase(str(path.resolve()))


def block_reason(path):
    if git(["status", "--porcelain"], path):
        return "有未提交改动"
    head = git(["rev-parse", "HEAD"], path)
    trunk = git(["rev-parse", "origin/trunk"], path)
    if head == trunk:
        return None
    upstream = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}"],
        cwd=path,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if upstream.returncode != 0:
        return "本地分支还没有上游"
    ahead = git(["rev-list", "--count", "@{upstream}..HEAD"], path)
    if ahead != "0":
        return "有未推送提交"
    return None


def inspect_slots(slots_dir, status, occupied):
    free = []
    skipped = []
    for path in slot_dirs(slots_dir):
        entry = {"path": str(path)}
        if not is_slot_repo(path):
            entry["reason"] = "不是独立的 Git 根目录"
            skipped.append(entry)
            continue
        resolved = os.path.normcase(str(path.resolve()))
        conflict = next((item for item in occupied if status.overlaps(resolved, item)), None)
        if conflict:
            entry["reason"] = f"已被占用：{conflict}"
            skipped.append(entry)
            continue
        reason = block_reason(path)
        if reason:
            entry["reason"] = reason
            skipped.append(entry)
            continue
        free.append(path)
    return free, skipped


def result_for(path, created, skipped):
    unity = path / "project"
    return {
        "path": str(path),
        "unity_project": str(unity) if unity.is_dir() else None,
        "created": created,
        "skipped": skipped,
    }


def show():
    template, base, slots_dir = load_config()
    template = require_base(template)
    status = agent_status()
    with status.locked():
        free, skipped = inspect_slots(slots_dir, status, occupied_paths(status))
    return {
        "template": str(template),
        "base": str(base),
        "slots_dir": str(slots_dir),
        "free": [str(path) for path in free],
        "skipped": skipped,
    }


def next_path(slots_dir):
    used = set()
    if slots_dir.is_dir():
        for child in slots_dir.iterdir():
            match = re.fullmatch(r"MyBuddy-UI-(\d+)", child.name)
            if match:
                used.add(int(match.group(1)))
    number = 1
    while number in used:
        number += 1
    return slots_dir / f"MyBuddy-UI-{number:02d}"


def refresh_template(template):
    template = require_base(template)
    git(["fetch", "origin", "trunk"], template)
    git(["checkout", "-B", "trunk", "origin/trunk"], template)
    git(["reset", "--hard", "origin/trunk"], template)
    git(["clean", "-fd"], template)
    return template


def copy_template(template, target):
    result = subprocess.run(
        [
            "robocopy",
            str(template),
            str(target),
            "/E",
            "/COPY:DAT",
            "/DCOPY:DAT",
            "/R:1",
            "/W:1",
            "/NFL",
            "/NDL",
            "/NJH",
            "/NJS",
        ],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if result.returncode >= 8:
        detail = (result.stderr or result.stdout or "").strip()
        raise SlotError(detail or f"复制模板失败，robocopy 退出码 {result.returncode}")


def create_slot(template, target):
    if target.exists():
        raise SlotError(f"目标目录已存在：{target}")
    template = refresh_template(template)
    target.parent.mkdir(parents=True, exist_ok=True)
    copy_template(template, target)


def acquire(create):
    template, _, slots_dir = load_config()
    template = require_base(template)
    status = agent_status()
    target = None
    for _ in range(5):
        with status.locked():
            free, skipped = inspect_slots(slots_dir, status, occupied_paths(status))
            if free:
                return result_for(free[0], False, skipped)
            if not create:
                raise SlotError("没有可复用的工作树。需要新建时运行 acquire --create。")
            target = next_path(slots_dir)
        try:
            create_slot(template, target)
            break
        except SlotError:
            if target.exists():
                continue
            raise
    else:
        raise SlotError("连续几次都没能新建工作树。")
    with status.locked():
        free, skipped = inspect_slots(slots_dir, status, occupied_paths(status))
    matched = [
        path for path in free
        if os.path.normcase(str(path.resolve())) == os.path.normcase(str(target.resolve()))
    ]
    if not matched:
        raise SlotError(f"已创建 {target}，但它现在不能分配。请先运行 show。")
    return result_for(target, True, skipped)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("show")
    command = commands.add_parser("acquire")
    command.add_argument("--create", action="store_true", help="没有可复用工作树时，从远端主干新建一个")
    return parser.parse_args()


def main():
    args = arguments()
    try:
        result = show() if args.action == "show" else acquire(args.create)
    except (SlotError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
