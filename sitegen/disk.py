from collections.abc import Mapping
from pathlib import Path

from sitegen.settings import DOMAIN_FILE, PREFIXES, TEMPLATE_FOLDER, TEXT_FOLDER

SOURCE_PATTERNS = (DOMAIN_FILE, f"{TEMPLATE_FOLDER}/*.html", f"{TEXT_FOLDER}/*.json")


def read_sources(root: Path) -> dict[str, str]:
    files = [path for pattern in SOURCE_PATTERNS for path in sorted(root.glob(pattern)) if path.is_file()]
    return {_relative(root, path): path.read_text(encoding="utf-8") for path in files}


def changed_pages(root: Path, pages: Mapping[str, str]) -> list[str]:
    return [address for address, content in pages.items() if _committed_page(root, address) != content]


def stray_pages(root: Path, pages: Mapping[str, str]) -> list[str]:
    produced = {page_file(address) for address in pages}
    folders = [root / prefix.lstrip("/") for prefix in PREFIXES.values() if prefix]
    found = {_relative(root, path) for folder in folders for path in folder.rglob("*.html")}
    return sorted(found - produced)


def write_pages(root: Path, pages: Mapping[str, str]) -> None:
    for address, content in pages.items():
        path = root / page_file(address)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def page_file(address: str) -> str:
    relative = address.lstrip("/")
    return f"{relative}index.html" if address.endswith("/") else relative


def _committed_page(root: Path, address: str) -> str | None:
    path = root / page_file(address)
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()
