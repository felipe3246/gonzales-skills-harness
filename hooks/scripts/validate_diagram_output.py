#!/usr/bin/env python3
"""PostToolUse validator for diagram files written by the agent.

  *.drawio  -> drawio/scripts/validate-drawio.sh
  *.html    -> diagram-design/scripts/self_check.py, only when the file carries
               the diagram-design design-system signature: the Geist Mono
               Google Fonts stylesheet, an inline <svg>, the full palette
               quartet (paper, ink, muted, accent as --color-* or short
               names) and a template mark (brand accent value, the
               "eyebrow" class or data-motion-root). Ordinary HTML is ignored.

Validators run only from trusted locations, never from the workspace being
edited: the --skills-dir flag, the skills/ folder next to this hook's own
hooks/ folder (a repository checkout of these hooks), then the client's
profile skill folder (~/.claude/skills, ~/.agents/skills, ~/.kiro/skills,
~/.gemini/config/skills). Missing validators are skipped with a note on
stderr. This hook is the single
registration point for these validators (nothing is declared in SKILL.md).

Usage: validate_diagram_output.py --client claude|codex|kiro|antigravity [--skills-dir DIR]
"""
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import hook_io  # noqa: E402

DRAWIO = Path("drawio/scripts/validate-drawio.sh")
SELF_CHECK = Path("diagram-design/scripts/self_check.py")
PROFILE_SKILLS = {
    "claude": ".claude/skills",
    "codex": ".agents/skills",
    "kiro": ".kiro/skills",
    "antigravity": ".gemini/config/skills",
}
FONT_LINK = re.compile(r"""<link\b[^>]*href\s*=\s*["']https://fonts\.googleapis\.com/css2\?[^"']*"""
                       r"""family=Geist\+Mono""", re.IGNORECASE)
INLINE_SVG = re.compile(r"<svg\b", re.IGNORECASE)
PALETTE = ("paper", "ink", "muted", "accent")
BRAND_ACCENTS = re.compile(r"--(?:color-)?accent\s*:\s*#(eb6c36|f08a59|f7591f|ff5a36)\b", re.IGNORECASE)
TEMPLATE_MARKS = re.compile(r"""class\s*=\s*["'][^"']*\beyebrow\b|\bdata-motion-root\b""")
MAX_FEEDBACK = 4000


def has_palette(text):
    return any(all(re.search(rf"--{prefix}{name}\s*:", text) for name in PALETTE)
               for prefix in ("color-", ""))


def is_diagram_design_html(text):
    return bool(FONT_LINK.search(text) and INLINE_SVG.search(text) and has_palette(text)
                and (BRAND_ACCENTS.search(text) or TEMPLATE_MARKS.search(text)))


def skill_roots(event, args):
    """Trusted validator locations only; the edited workspace is never searched."""
    roots = [Path(args.skills_dir).expanduser()] if args.skills_dir else []
    roots.append(Path(__file__).resolve().parents[2] / "skills")
    roots.append(Path.home() / PROFILE_SKILLS[event.client])
    return roots


def find_tool(relative, roots):
    for root in roots:
        candidate = root / relative
        if candidate.is_file():
            return candidate
    return None


def run_tool(argv, tool):
    """Run a trusted validator from its own folder (never the edited workspace)."""
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=100,
                                cwd=str(tool.parent))
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"could not run {argv[1]}: {exc}"
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def check_file(path, roots):
    """Return (problem report or '', skip note or ''). path is absolute."""
    path = os.path.abspath(path)
    suffix = Path(path).suffix.lower()
    if suffix not in (".drawio", ".html", ".htm") or not os.path.isfile(path):
        return "", ""
    if suffix == ".drawio":
        tool = find_tool(DRAWIO, roots)
        if tool is None:
            return "", f"validate-drawio.sh not found; {path} was not validated"
        ok, output = run_tool(["/bin/bash", str(tool), path], tool)
    else:
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError:
            return "", ""
        if not is_diagram_design_html(text):
            return "", ""
        tool = find_tool(SELF_CHECK, roots)
        if tool is None:
            return "", f"diagram-design self_check.py not found; {path} was not validated"
        # -I: isolated mode (no PYTHON* variables, no user site, no script or current
        # folder on sys.path). self_check.py imports only the standard library.
        ok, output = run_tool([sys.executable or "python3", "-I", str(tool), path], tool)
    return ("" if ok else f"{path} failed validation:\n{output}"), ""


def handle(event, args):
    if event.kind != "write":
        return hook_io.noop(event)
    roots = skill_roots(event, args)
    problems, notes = [], []
    for path in event.file_paths:
        problem, note = check_file(path, roots)
        if problem:
            problems.append(problem)
        if note:
            notes.append(note)
    if notes:
        sys.stderr.write("\n".join(notes) + "\n")
    if not problems:
        return hook_io.noop(event)
    report = "\n\n".join(problems)
    if len(report) > MAX_FEEDBACK:
        report = report[:MAX_FEEDBACK] + "\n... (truncated)"
    return hook_io.post_tool_feedback(event, report + "\nFix the diagram and validate it again.")


if __name__ == "__main__":
    sys.exit(hook_io.run(handle, "PostToolUse", __doc__.splitlines()[0], [
        (("--skills-dir",), {"help": "folder that contains drawio/ and diagram-design/"}),
    ]))
