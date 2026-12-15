"""Install the optional ub-mode tools once per profile under the setup lock."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
import install_hooks as files  # noqa: E402

PINS = {
    "crapper": "fdd0c01387e4211c74b23c2cdd11c06d90883838",
    "dryer": "ad371d460854b937039410d2c3889a4da94a753a",
    "mutator": "264dc965fa79b60942018143e7e323b517635a69",
}
DEPENDENCIES = ("tree-sitter==0.27.0", "tree-sitter-language-pack==1.29.0")


def target(home, path, content, mode):
    old, info = files.read_target(path)
    if old is not None and old != content:
        raise files.Refusal(f"{path} differs from the expected installation. "
                            "See docs/plugins.md#install-the-gate-tools")
    return files.Target(path, f"~/{path.relative_to(home)}", old, info, content, mode, "ub-mode")


def wrapper(home, python, name):
    path = home / ".local/bin" / name
    script = ('#!/bin/sh\n# Installed by gonzales-skills-harness\n'
              f'exec {shlex.quote(str(python))} -I -m {name} "$@"\n')
    item = target(home, path, script.encode(), 0o755)
    if item.old is not None and not os.access(path, os.X_OK):
        raise files.Refusal(f"{path} is not executable")
    return item


def check_revision(folder, pin):
    head, _ = files.read_target(folder / ".git/HEAD")
    if not head or head.strip() != pin.encode():
        raise files.Refusal(f"{folder} is not at the pinned commit {pin}")


def checkout(folder, pin):
    folder.mkdir()
    url = f"https://github.com/unclebob/{folder.name}.git"
    # Never let a caller's GIT_DIR or GIT_WORK_TREE redirect the checkout.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    for args in (("init", "-q"), ("fetch", "-q", "--depth=1", url, pin),
                 ("checkout", "-q", "--detach", pin)):
        subprocess.run(["git", *args], cwd=folder, env=env, check=True)
    check_revision(folder, pin)


def build(root, python):
    for name, pin in PINS.items():
        checkout(root / name, pin)
    subprocess.run([sys.executable, "-I", "-m", "venv", root / ".venv"], cwd=root, check=True)
    subprocess.run([python, "-I", "-m", "pip", "--isolated", "install", "--no-input",
                    "--disable-pip-version-check", "--quiet", *DEPENDENCIES, *(root / name for name in PINS)],
                   cwd=root, check=True)


def verify(root, python):
    for name in PINS:
        subprocess.run([python, "-I", "-B", "-m", name, "--help"], cwd=root,
                       stdout=subprocess.DEVNULL, check=True)


def plan_install(home, root, python):
    data = json.dumps({"tools": PINS, "dependencies": DEPENDENCIES}, indent=2) + "\n"
    manifest = target(home, root / "installed.json", data.encode(), 0o644)
    if manifest.old is None:
        if root.exists():
            raise files.Refusal(f"{root} already exists without a manifest. Move it aside first")
        if not shutil.which("git"):
            raise files.Refusal("git is required to fetch ub-mode tools")
    else:
        files.check_ancestors(python)
        if not python.is_file() or not os.access(python, os.X_OK):
            raise files.Refusal(f"{python} is missing or unusable. Move {root} aside and retry")
        for name, pin in PINS.items():
            check_revision(root / name, pin)
    return files.checked([manifest, *(wrapper(home, python, name) for name in PINS)])


def publish(root, python, plan):
    # Virtual environments record absolute paths. Build at the final path,
    # publishing the manifest and commands only after all three start.
    created = None
    if plan[0].action == "create":
        root.mkdir(mode=0o700, parents=True)
        created = root.lstat()
    try:
        if created:
            build(root, python)
        verify(root, python)
        files.publish_all(plan)
    except BaseException:
        if created and root.exists() and os.path.samestat(root.lstat(), created):
            shutil.rmtree(root)
        raise


def install(home, dry_run):
    root = home / ".local/share/ub-mode"
    python = root / ".venv/bin/python"
    plan = plan_install(home, root, python)
    print("GitHub unclebob:", ", ".join(f"{name}@{pin}" for name, pin in PINS.items()))
    print("Python:", ", ".join(DEPENDENCIES))
    for item in plan:
        prefix = "would " if dry_run and item.action != "unchanged" else ""
        print(f"{item.display}: {prefix}{item.action}", flush=True)
    if not dry_run:
        publish(root, python, plan)
    if str(home / ".local/bin") not in os.get_exec_path():
        print('Add to PATH: export PATH="$HOME/.local/bin:$PATH"')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    opts = parser.parse_args()
    if sys.version_info < (3, 11):
        sys.exit("ub-mode tools require python3 3.11+ with venv")
    try:
        install(opts.home.absolute(), opts.dry_run)
    except (files.Refusal, files.Interrupted, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"ub-mode: {exc}")


if __name__ == "__main__":
    main()
