#!/usr/bin/env python3
"""Stop hook (Principle 5): warn once when registered scratch files remain.

Protocol: while working, the agent appends every scratch path it creates, one
absolute path per line, to $TMPDIR/gonzales-harness-scratch-<session_id>
("#" starts a comment). At Stop this hook lists the registered paths that
still exist and asks the agent, once, to delete them or explain why they stay.

Stop condition (no infinite Stop loop):
  * never continues when the client says this turn is already a Stop-hook
    continuation (claude/codex `stop_hook_active`, antigravity
    `continuationActive`);
  * warns at most once for the same set of leftovers (state file
    <marker>.warned), which also bounds clients without such a flag (kiro).

Usage: check_scratch_cleanup.py --client claude|codex|kiro|antigravity
"""
import hashlib
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import hook_io  # noqa: E402

MAX_LISTED = 20


def marker_path(session_id):
    return Path(tempfile.gettempdir()) / f"gonzales-harness-scratch-{hook_io.safe_name(session_id)}"


def leftovers(marker):
    try:
        lines = marker.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    found = []
    for line in lines:
        path = line.strip()
        if path and not path.startswith("#") and os.path.lexists(path) and path not in found:
            found.append(path)
    return found


def handle(event, args):
    marker = marker_path(event.session_id)
    remaining = leftovers(marker)
    if not remaining or event.stop_active:
        return hook_io.noop(event)
    digest = hashlib.sha256("\n".join(sorted(remaining)).encode("utf-8")).hexdigest()
    state = Path(str(marker) + ".warned")
    try:
        if state.read_text(encoding="utf-8").strip() == digest:
            return hook_io.noop(event)
    except OSError:
        pass
    if os.path.islink(state):
        return hook_io.noop(event)
    state.write_text(digest + "\n", encoding="utf-8")
    listed = "\n".join(f"  - {p}" for p in remaining[:MAX_LISTED])
    more = f"\n  ... and {len(remaining) - MAX_LISTED} more" if len(remaining) > MAX_LISTED else ""
    return hook_io.stop_continue(event, (
        "Scratch files registered for this session still exist (Principle 5: clean up "
        f"temporary work):\n{listed}{more}\nDelete the ones you created as scratch, or say in "
        f"your report why they stay. Registry: {marker}. This reminder is shown only once."))


if __name__ == "__main__":
    sys.exit(hook_io.run(handle, "Stop", __doc__.splitlines()[0]))
