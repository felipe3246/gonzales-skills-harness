#!/usr/bin/env python3
"""PostToolUse validator for diagram files written by the agent.

  *.drawio  -> drawio/scripts/validate-drawio.sh
  *.html    -> diagram-design/scripts/self_check.py, only when the file carries
               the diagram-design template signature (Google Fonts stylesheet
               with Geist Mono, an accessible <svg role="img" aria-labelledby>,
               and a template token such as --color-paper / Instrument Serif).
               Ordinary HTML is ignored.

Validators are looked up in the installed skills, so a moved clone keeps
working: --skills-dir / $GONZALES_HARNESS_SKILLS_DIR, then the skills/ folder
next to this hooks/ folder (repository checkout), then the client's profile
skill folder, then the project skill folders under the working directory.
Missing validators are skipped with a note on stderr. This hook is the single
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
PROJECT_SKILLS = (".claude/skills", ".agents/skills", ".kiro/skills")
FONT_LINK = re.compile(r"""<link\b[^>]*href=["']https://fonts\.googleapis\.com/css2\?[^"']*"""
                       r"""family=Geist\+Mono""", re.IGNORECASE)
ACCESSIBLE_SVG = re.compile(r"<svg\b(?=[^>]*\brole=[\"']img[\"'])(?=[^>]*\baria-labelledby=)",
                            re.IGNORECASE)
TEMPLATE_TOKENS = ("--color-paper", "--color-ink", "Instrument+Serif", "data-motion-root")
MAX_FEEDBACK = 4000


def is_diagram_design_html(text):
    return bool(FONT_LINK.search(text) and ACCESSIBLE_SVG.search(text)
                and any(token in text for token in TEMPLATE_TOKENS))


def skill_roots(event, args):
    roots = []
    configured = args.skills_dir or os.environ.get("GONZALES_HARNESS_SKILLS_DIR")
    if configured:
        roots.append(Path(configured).expanduser())
    roots.append(Path(__file__).resolve().parents[2] / "skills")
    roots.append(Path.home() / PROFILE_SKILLS[event.client])
    roots.extend(Path(event.cwd) / rel for rel in PROJECT_SKILLS)
    return roots


def find_tool(relative, roots):
    for root in roots:
        candidate = root / relative
        if candidate.is_file():
            return candidate
    return None


def run_tool(argv, cwd):
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=100, cwd=cwd)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"could not run {argv[1]}: {exc}"
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def check_file(path, roots, cwd):
    """Return (problem report or '', skip note or '')."""
    suffix = Path(path).suffix.lower()
    if suffix not in (".drawio", ".html", ".htm") or not os.path.isfile(path):
        return "", ""
    if suffix == ".drawio":
        tool = find_tool(DRAWIO, roots)
        if tool is None:
            return "", f"validate-drawio.sh not found; {path} was not validated"
        ok, output = run_tool(["bash", str(tool), path], cwd)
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
        ok, output = run_tool([sys.executable or "python3", str(tool), path], cwd)
    return ("" if ok else f"{path} failed validation:\n{output}"), ""


def handle(event, args):
    if event.kind != "write":
        return hook_io.noop(event)
    roots = skill_roots(event, args)
    problems, notes = [], []
    for path in event.file_paths:
        problem, note = check_file(path, roots, event.cwd)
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
