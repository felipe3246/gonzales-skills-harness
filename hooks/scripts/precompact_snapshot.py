#!/usr/bin/env python3
"""PreCompact hook (Claude Code): save a light snapshot outside the workspace.

Writes $TMPDIR/gonzales-harness-<uid>/precompact/<session>-<UTC time>.json with
the branch, `git status --short`, the working directory, the compaction
trigger and the session metadata. Never writes inside the workspace: if the
snapshot folder would fall inside the git work tree (or the working
directory), or is not private to the user (symlink, other owner, group or
other permission bits), the hook skips with a note. It never blocks the
compaction.

After saving, Claude Code's PreCompact hook keeps the new snapshot and
prunes snapshot files past the 14-day limit. It also prunes snapshots of
folders that were present when recorded and are now proven gone. The system
may clear its temporary folder sooner.

Usage: precompact_snapshot.py --client claude
"""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import hook_io  # noqa: E402

MAX_STATUS_LINES = 200


def git(cwd, *args):
    try:
        result = subprocess.run(["git", "-C", cwd] + list(args), capture_output=True, text=True,
                                timeout=10, env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.rstrip("\n") if result.returncode == 0 else None


def inside(path, folder):
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def snapshot_folder(base):
    folder = hook_io.private_dir(str(base)) / hook_io.SNAPSHOT_DIR
    try:
        os.mkdir(folder, 0o700)
    except FileExistsError:
        pass
    hook_io.check_private(folder, directory=True)
    return folder


def handle(event, args):
    cwd = event.cwd
    top = git(cwd, "rev-parse", "--show-toplevel")
    base = Path(tempfile.gettempdir())
    workspace = [p for p in (top, cwd) if p]
    if any(inside(str(base), w) for w in workspace):
        sys.stderr.write(f"precompact snapshot skipped: {base} is inside the workspace\n")
        return hook_io.noop(event)
    try:
        folder = snapshot_folder(base)
    except (hook_io.UnsafePath, OSError) as exc:
        sys.stderr.write(f"precompact snapshot skipped: {exc}\n")
        return hook_io.noop(event)
    status = git(cwd, "status", "--short") if top else None
    lines = status.splitlines() if status else []
    now = datetime.datetime.now(datetime.timezone.utc)
    snapshot = {
        "created_at": now.isoformat(timespec="seconds"),
        "client": event.client,
        "session_id": event.session_id,
        "trigger": event.raw.get("trigger", ""),
        "transcript_path": event.raw.get("transcript_path", ""),
        "cwd": cwd,
        "repository": top or "",
        "folder_present": os.path.isdir(top or cwd),
        "branch": (git(cwd, "branch", "--show-current") or "") if top else "",
        "head": (git(cwd, "rev-parse", "--short", "HEAD") or "") if top else "",
        "status_short": lines[:MAX_STATUS_LINES],
        "status_truncated": len(lines) > MAX_STATUS_LINES,
    }
    name = f"{hook_io.safe_name(event.session_id)}-{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    fd, tmp = tempfile.mkstemp(dir=str(folder), prefix=".snapshot.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as handle_out:
        json.dump(snapshot, handle_out, indent=2, ensure_ascii=False)
        handle_out.write("\n")
    os.replace(tmp, folder / name)
    sys.stderr.write(f"precompact snapshot: {folder / name}\n")
    try:
        hook_io.prune_snapshots(folder.parent, check_recorded_folders=True, keep_name=name)
    except Exception:
        pass
    return hook_io.noop(event)


if __name__ == "__main__":
    sys.exit(hook_io.run(handle, "PreCompact", __doc__.splitlines()[0]))
