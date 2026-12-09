#!/usr/bin/env python3
"""Stop hook (Principle 5): warn once when registered scratch files remain.

The agent appends one absolute scratch path per line to the session's
GONZALES_SCRATCH_REGISTRY, if supplied by the launcher, or to
$TMPDIR/gonzales-harness-<uid>/scratch-<session_id> when the ID is known.
Lines starting with "#" are comments. The folder must be private to the user (mode 0700,
owned by them, not a symlink; create it with `mkdir -m 700`), and the
registry a regular file owned by the user; anything else is ignored. At Stop
this hook lists the registered paths that still exist and asks the agent,
once, to delete them or explain why they stay.

On a finished turn this hook refreshes the session's registry if present.
It prunes snapshot files and other sessions' registries past the 14-day
limit, and other sessions' warning markers of any age whose registry is gone.
The system may clear its temporary folder sooner.

Stop condition (no infinite Stop loop):
  * never continues when the client says this turn is already a Stop-hook
    continuation (claude/codex `stop_hook_active`, antigravity
    `continuationActive`);
  * warns at most once for the same set of leftovers: the marker
    scratch-<session>.warned-<digest> is created with O_CREAT | O_EXCL |
    O_NOFOLLOW, so an existing (or planted) marker means "already warned".

Usage: check_scratch_cleanup.py --client claude|codex|kiro|antigravity
       check_scratch_cleanup.py --new-registry
"""
import hashlib
import os
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import hook_io  # noqa: E402

MAX_LISTED = 20


def registry_path(session_id):
    directory = hook_io.private_dir()
    supplied = os.environ.get("GONZALES_SCRATCH_REGISTRY")
    if not supplied:
        return directory / f"scratch-{hook_io.safe_name(session_id)}"
    path = Path(supplied)
    if (path.parent not in (directory, directory.resolve())
            or not re.fullmatch(r"scratch-[A-Za-z0-9_-]+", path.name)):
        raise hook_io.UnsafePath(f"GONZALES_SCRATCH_REGISTRY must name a scratch file inside {directory}")
    return directory / path.name


def leftovers(registry):
    if not os.path.lexists(registry):
        return []
    hook_io.check_private(registry, directory=False)
    with open(registry, encoding="utf-8", errors="replace") as handle:
        lines = handle.read(1024 * 1024).splitlines()
    try:
        os.utime(registry, follow_symlinks=False)
    except (OSError, NotImplementedError):
        pass
    found = []
    for line in lines:
        path = line.strip()
        if path and not path.startswith("#") and os.path.lexists(path) and path not in found:
            found.append(path)
    return found


def first_warning(registry, remaining):
    """Create the per-digest marker atomically; False if it already exists."""
    digest = hashlib.sha256("\n".join(sorted(remaining)).encode("utf-8")).hexdigest()[:32]
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        os.close(os.open(f"{registry}.warned-{digest}", flags, 0o600))
    except FileExistsError:
        return False
    return True


def reminder(event, registry, remaining):
    listed = "\n".join(f"  - {p}" for p in remaining[:MAX_LISTED])
    more = f"\n  ... and {len(remaining) - MAX_LISTED} more" if len(remaining) > MAX_LISTED else ""
    return hook_io.stop_continue(event, (
        "Scratch files registered for this session still exist (Principle 5: clean up "
        f"temporary work):\n{listed}{more}\nDelete the ones you created as scratch, or say in "
        f"your report why they stay. Registry: {registry}. This reminder is shown only once."))


def handle(event, args):
    if event.stop_active:
        return hook_io.noop(event)
    try:
        registry = registry_path(event.session_id)
        remaining = leftovers(registry)
    except (hook_io.UnsafePath, OSError) as exc:
        sys.stderr.write(f"scratch registry ignored: {exc}\n")
        return hook_io.noop(event)
    try:
        keep = {registry.name, "scratch-" + hook_io.safe_name(event.session_id)}
        hook_io.prune_scratch(registry.parent, keep)
        hook_io.prune_snapshots(registry.parent)
    except Exception:
        pass
    try:
        warn = remaining and first_warning(registry, remaining)
    except (hook_io.UnsafePath, OSError) as exc:
        sys.stderr.write(f"scratch registry ignored: {exc}\n")
        return hook_io.noop(event)
    return reminder(event, registry, remaining) if warn else hook_io.noop(event)


if __name__ == "__main__":
    if sys.argv[1:] == ["--new-registry"]:
        try:
            fd, path = tempfile.mkstemp(prefix="scratch-", dir=hook_io.private_dir())
            os.close(fd)
            print(path)
        except (OSError, hook_io.UnsafePath) as exc:
            sys.exit(f"could not create scratch registry: {exc}")
    else:
        sys.exit(hook_io.run(handle, "Stop", "Check registered scratch at Stop. "
                             "Use --new-registry alone to create a registry for a session."))
