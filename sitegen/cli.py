import sys
from collections.abc import Sequence
from pathlib import Path

from sitegen.disk import changed_pages, page_file, read_sources, stray_pages, write_pages
from sitegen.model import BuildError, Site
from sitegen.site import build_site

ACCEPTED_ARGUMENTS = ([], ["--check"])
USAGE = """usage: python3 build.py [--check]
  python3 build.py           write the pages
  python3 build.py --check   exit 1 if the committed pages differ from what the sources produce"""


def main(root: Path, arguments: Sequence[str]) -> int:
    if list(arguments) not in ACCEPTED_ARGUMENTS:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        site = build_site(read_sources(root))
    except BuildError as error:
        print(f"build.py: stopped, nothing was written.\n{error}", file=sys.stderr)
        return 1
    for warning in site.warnings:
        _warn(warning)
    return check(root, site) if arguments else write(root, site)


def write(root: Path, site: Site) -> int:
    changed = changed_pages(root, site.pages)
    write_pages(root, {address: site.pages[address] for address in changed})
    for path in stray_pages(root, site.pages):
        _warn(f"{path} is not produced by any source; delete it if it is stale")
    unchanged = len(site.pages) - len(changed)
    print(f"build.py: {len(site.pages)} pages, {len(changed)} written, {unchanged} unchanged")
    return 0


def check(root: Path, site: Site) -> int:
    findings = [
        *(
            f"{page_file(address)} is not what the sources produce"
            for address in changed_pages(root, site.pages)
        ),
        *(f"{path} is not produced by any source" for path in stray_pages(root, site.pages)),
    ]
    for finding in findings:
        print(f"build.py --check: {finding}", file=sys.stderr)
    if findings:
        print("Run: python3 build.py", file=sys.stderr)
        return 1
    print(f"build.py --check: all {len(site.pages)} pages match the sources")
    return 0


def _warn(message: str) -> None:
    print(f"build.py: warning: {message}", file=sys.stderr)
