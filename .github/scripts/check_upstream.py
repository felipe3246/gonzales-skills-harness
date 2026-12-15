"""Check the manifest against pinned public source archives or report upstream drift."""

import argparse
from contextlib import contextmanager
import difflib
import gzip
import hashlib
from http.client import HTTPException
import io
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import urlopen
import zlib


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "tests/data/upstream-identical.tsv"
# Directory mappings end in "/". The pins come from docs/references.md.
SOURCES = (
    ("cathrynlavery/diagram-design", "dc1ace47b99a419e42d01a03cb6ace5346efa8ae",
     "skills/diagram-design/", "skills/diagram-design/"),
    ("anthropics/skills", "33375500bcea98d610eb30ce10ac4e59b89c390d",
     "skills/skill-creator/", "skills/skill-creator/"),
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
# docs/references.md cites these pins by tag.
TAGS = {"24fe0ef7737efae15c87225755e9f6f5965e4888": "v1.3.1"}

DRIFT_LIMITS = (
    "The report compares with the head of the default branch only and does not list tags or releases.",
    "A path renamed inside a location appears as removed and added. "
    "A path moved out of the location appears only as removed.",
    "An added path is an upstream file this repository has not copied.",
    "The run downloads ten archives, about 79 MB on 2026-12-14.",
    "The report compares only the contents of regular files, "
    "so it omits symbolic links and files with only a mode change.",
)


def map_local_path(upstream_path, upstream_location, local_location):
    if upstream_location.endswith("/"):
        if upstream_path.startswith(upstream_location) and upstream_path != upstream_location:
            return local_location + upstream_path[len(upstream_location):]
    elif upstream_path == upstream_location:
        return local_location
    return None


def matching_source(row, sources):
    _, local_path, owner_repo, commit, upstream_path = row
    for source in sources:
        repo, pin, upstream_location, local_location = source
        if (owner_repo == repo and commit == pin
                and map_local_path(upstream_path, upstream_location, local_location) == local_path):
            return source
    return None


@contextmanager
def open_archive(content):
    try:
        uncompressed = gzip.decompress(content)
    except (OSError, EOFError, zlib.error) as exc:
        raise ValueError(f"damaged gzip archive: {exc}") from exc
    with io.BytesIO(uncompressed) as stream, tarfile.open(fileobj=stream, mode="r:") as archive:
        yield archive


@contextmanager
def pinned_archive(content, commit, require_comment=False):
    with open_archive(content) as archive:
        comment = archive.pax_headers.get("comment")
        if (require_comment or comment is not None) and comment != commit:
            raise ValueError(f"archive commit must be {commit}, found {comment!r}")
        yield archive


def archive_rows(content, sources, local_hashes, *, require_comment=False):
    rows, mapped_paths = [], set()
    with pinned_archive(content, sources[0][1], require_comment=require_comment) as archive:
        for member in archive:
            # Codeload places all paths under a single archive root directory.
            upstream_path = member.name.partition("/")[2]
            for owner_repo, commit, upstream_location, local_location in sources:
                local_path = map_local_path(upstream_path, upstream_location, local_location)
                if local_path is None:
                    continue
                if local_path in mapped_paths:
                    raise ValueError(f"duplicate mapped archive path in {owner_repo}: {upstream_path}")
                mapped_paths.add(local_path)
                if not member.isfile() or local_path not in local_hashes:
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


def download_archive(owner_repo, ref):
    url = f"https://codeload.github.com/{owner_repo}/tar.gz/{ref}"
    for attempt in range(2):
        try:
            with urlopen(url, timeout=30) as response:
                return response.read()
        except (OSError, HTTPException):
            if attempt == 1:
                raise


def pinned_rows(local_hashes):
    archives = {}
    for source in SOURCES:
        archives.setdefault(source[:2], []).append(source)
    rows = []
    for (owner_repo, commit), sources in archives.items():
        ref = TAGS.get(commit, commit)
        try:
            content = download_archive(owner_repo, ref)
            rows.extend(archive_rows(content, sources, local_hashes, require_comment=commit in TAGS))
        except (OSError, HTTPException, tarfile.TarError, ValueError) as exc:
            raise ValueError(f"{owner_repo}@{ref}: {exc}") from exc
    return rows


def drift_groups(sources):
    groups = {}
    for owner_repo, commit, location, _ in sources:
        locations = groups.setdefault((owner_repo, commit), [])
        if location not in locations:
            locations.append(location)
    return groups


def location_hashes(archive, locations):
    hashes = {location: {} for location in locations}
    for member in archive:
        if not member.isfile():
            continue
        upstream_path = member.name.partition("/")[2]
        matches = [location for location in hashes
                   if map_local_path(upstream_path, location, location) is not None]
        if not matches:
            continue
        with archive.extractfile(member) as stream:
            digest = hashlib.sha256(stream.read()).hexdigest()
        for location in matches:
            hashes[location][upstream_path] = digest
    return hashes


def read_drift(owner_repo, commit, locations):
    ref = TAGS.get(commit, commit)
    try:
        with pinned_archive(download_archive(owner_repo, ref), commit,
                            require_comment=commit in TAGS) as archive:
            pinned = location_hashes(archive, locations)
        missing = [printable(location) for location, paths in pinned.items() if not paths]
        if missing:
            raise ValueError("source has no matching files at the pin: " + ", ".join(missing))
        ref = "HEAD"
        with open_archive(download_archive(owner_repo, ref)) as archive:
            head_commit = archive.pax_headers.get("comment")
            if not isinstance(head_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", head_commit):
                raise ValueError(f"head archive carries no commit, found {head_commit!r}")
            head = location_hashes(archive, locations)
    except (OSError, HTTPException, tarfile.TarError, ValueError) as exc:
        raise ValueError(f"{owner_repo}@{ref}: {exc}") from exc
    return head_commit, pinned, head


def printable(text):
    return "".join(
        char if char.isprintable() and char.isascii() else char.encode("unicode_escape").decode("ascii")
        for char in text
    )


def format_drift(owner_repo, commit, head_commit, pinned, head):
    tag = f" ({TAGS[commit]})" if commit in TAGS else ""
    lines = [owner_repo, f"  pinned: {commit}{tag}", f"  head: {head_commit}"]
    for location, before in pinned.items():
        after = head[location]
        changed = [path for path in before.keys() & after.keys() if before[path] != after[path]]
        added = after.keys() - before.keys()
        removed = before.keys() - after.keys()
        entries = [
            f"    {kind}: {printable(path)}"
            for kind, paths in (("changed", changed), ("added", added), ("removed", removed))
            for path in sorted(paths)
        ]
        heading = f"  {printable(location)}:"
        lines.append(heading if entries else heading + " no changes")
        lines.extend(entries)
    return "\n".join(lines) + "\n"


def report_drift():
    status = 0
    for (owner_repo, commit), locations in drift_groups(SOURCES).items():
        try:
            head_commit, pinned, head = read_drift(owner_repo, commit, locations)
        except ValueError as exc:
            message = " ".join(str(exc).splitlines()) or type(exc).__name__
            print(f"check_upstream.py: {printable(message)}", file=sys.stderr)
            status = 1
            continue
        print(format_drift(owner_repo, commit, head_commit, pinned, head))
    return status


def write_manifest(text):
    with tempfile.TemporaryDirectory(dir=MANIFEST.parent) as stage:
        pending = Path(stage) / MANIFEST.name
        pending.write_bytes(text.encode("utf-8"))
        pending.replace(MANIFEST)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(["Limits of --drift:", *(f"  - {limit}" for limit in DRIFT_LIMITS)]),
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="regenerate the checked-in manifest")
    mode.add_argument("--drift", action="store_true",
                      help="report, for each upstream repository, the bundled paths that differ "
                           "between the pin and the head of the default branch; needs network, "
                           "writes nothing and exits 0 when every repository was read")
    args = parser.parse_args(argv)
    if args.drift:
        return report_drift()
    try:
        rows = pinned_rows(tracked_skill_hashes())
        expected = format_manifest(rows)
        if args.write:
            covered = {matching_source(row, SOURCES) for row in rows}
            missing = [source[3] for source in SOURCES if source not in covered]
            if missing:
                raise ValueError("source has no matching rows: " + ", ".join(missing))
        try:
            checked_in = MANIFEST.read_bytes().decode("utf-8")
        except FileNotFoundError:
            if not args.write:
                raise
            checked_in = ""
        differences = manifest_differences(checked_in, expected)
        if args.write:
            write_manifest(expected)
            for line in differences:
                print(line.removesuffix("\n"))
            print(f"Wrote {len(rows)} rows to {MANIFEST.relative_to(ROOT)}")
            return 0
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        message = " ".join(str(exc).splitlines()) or type(exc).__name__
        print(f"check_upstream.py: {message}", file=sys.stderr)
        return 1

    if differences:
        for line in differences:
            print(line.removesuffix("\n"), file=sys.stderr)
        print(f"{MANIFEST.relative_to(ROOT)} differs from the pinned archives. Review the diff "
              "and run python3 .github/scripts/check_upstream.py --write for intended changes.",
              file=sys.stderr)
        return 1
    print(f"Upstream manifest matches {len(rows)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
