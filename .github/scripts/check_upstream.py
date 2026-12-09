"""Check the manifest against pinned public source archives."""

import argparse
import difflib
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "tests/data/upstream-identical.tsv"
# Directory mappings end in "/". The pins come from docs/references.md.
SOURCES = (
    ("cathrynlavery/diagram-design", "dc1ace47b99a419e42d01a03cb6ace5346efa8ae",
     "skills/diagram-design/", "skills/diagram-design/"),
    ("anthropics/skills", "33375500bcea98d610eb30ce10ac4e59b89c390d",
     "skills/skill-creator/", "skills/skill-creator/"),
    # Peeled commit for v1.3.1.
    *(("mattpocock/skills", "24fe0ef7737efae15c87225755e9f6f5965e4888",
       f"skills/{area}/{skill}/", f"skills/{skill}/")
      for area, skills in (
          ("engineering", ("codebase-design", "domain-modeling", "grill-with-docs", "research")),
          ("productivity", ("grill-me", "grilling", "handoff", "teach")),
      ) for skill in skills),
    ("anthropics/claude-code", "dbdd79cebfae5891f5b0fab6f7773ea520d289a7",
     "plugins/frontend-design/skills/frontend-design/SKILL.md", "skills/frontend-design/SKILL.md"),
    ("jgraph/drawio-mcp", "eebe7def96409a15511a51fda958f4a620c2300a",
     "shared/mxfile.xsd", "skills/drawio/references/mxfile.xsd"),
)


def map_local_path(upstream_path, upstream_location, local_location):
    if upstream_location.endswith("/"):
        if upstream_path.startswith(upstream_location) and upstream_path != upstream_location:
            return local_location + upstream_path[len(upstream_location):]
    elif upstream_path == upstream_location:
        return local_location
    return None


def archive_rows(content, sources, local_hashes):
    rows = []
    with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
        for member in archive:
            if not member.isfile():
                continue
            # Codeload places all paths under a single archive root directory.
            upstream_path = member.name.partition("/")[2]
            for owner_repo, commit, upstream_location, local_location in sources:
                local_path = map_local_path(upstream_path, upstream_location, local_location)
                if local_path not in local_hashes:
                    continue
                with archive.extractfile(member) as stream:
                    digest = hashlib.sha256(stream.read()).hexdigest()
                if digest == local_hashes[local_path]:
                    rows.append((digest, local_path, owner_repo, commit, upstream_path))
    return rows


def format_manifest(rows):
    ordered = sorted(rows, key=lambda row: row[1])
    if len(ordered) != len({row[1] for row in ordered}):
        raise ValueError("pinned archives contain more than one match for a local path")
    return "".join("\t".join(row) + "\n" for row in ordered)


def manifest_differences(checked_in, expected):
    return list(difflib.unified_diff(
        checked_in.splitlines(keepends=True),
        expected.splitlines(keepends=True),
        fromfile="checked-in manifest", tofile="pinned archives", n=0, lineterm="",
    ))


def tracked_skill_hashes():
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", "skills/"], cwd=ROOT)
    hashes = {}
    for name in filter(None, paths.split(b"\0")):
        relative = os.fsdecode(name)
        local = ROOT / relative
        if local.is_file() and local.resolve() == local:
            hashes[relative] = hashlib.sha256(local.read_bytes()).hexdigest()
    return hashes


def pinned_rows(local_hashes):
    archives = {}
    for source in SOURCES:
        archives.setdefault(source[:2], []).append(source)
    rows = []
    for (owner_repo, commit), sources in archives.items():
        url = f"https://codeload.github.com/{owner_repo}/tar.gz/{commit}"
        with urlopen(url, timeout=30) as response:
            content = response.read()
        rows.extend(archive_rows(content, sources, local_hashes))
    return rows


def write_manifest(text):
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=MANIFEST.parent) as stage:
        pending = Path(stage) / MANIFEST.name
        pending.write_bytes(text.encode("utf-8"))
        pending.replace(MANIFEST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in manifest")
    args = parser.parse_args()
    try:
        rows = pinned_rows(tracked_skill_hashes())
        expected = format_manifest(rows)
        if args.write:
            write_manifest(expected)
            print(f"Wrote {len(rows)} rows to {MANIFEST.relative_to(ROOT)}")
            return 0
        checked_in = MANIFEST.read_bytes().decode("utf-8")
    except (OSError, subprocess.CalledProcessError, tarfile.TarError, ValueError) as exc:
        print(f"check_upstream.py: {exc}", file=sys.stderr)
        return 1

    differences = manifest_differences(checked_in, expected)
    if differences:
        for line in differences:
            print(line.removesuffix("\n"), file=sys.stderr)
        return 1
    print(f"Upstream manifest matches {len(rows)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
