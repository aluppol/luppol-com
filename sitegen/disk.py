from collections.abc import Mapping
from pathlib import Path

from sitegen.settings import DOMAIN_FILE, PREFIXES, TEMPLATE_FOLDER, TEXT_FOLDER

SOURCE_PATTERNS = (DOMAIN_FILE, f"{TEMPLATE_FOLDER}/*.html", f"{TEXT_FOLDER}/*.json")


def read_sources(root: Path) -> dict[str, str]:
    files = [path for pattern in SOURCE_PATTERNS for path in sorted(root.glob(pattern)) if path.is_file()]
    return {_relative(root, path): path.read_text(encoding="utf-8") for path in files}


def changed_files(root: Path, files: Mapping[str, str]) -> list[str]:
    return [address for address, content in files.items() if _committed_file(root, address) != content]


def stray_pages(root: Path, files: Mapping[str, str]) -> list[str]:
    produced = {output_path(address) for address in files}
    folders = [root / prefix.lstrip("/") for prefix in PREFIXES.values() if prefix]
    found = {_relative(root, path) for folder in folders for path in folder.rglob("*.html")}
    return sorted(found - produced)


def write_files(root: Path, files: Mapping[str, str]) -> None:
    for address, content in files.items():
        path = root / output_path(address)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def output_path(address: str) -> str:
    relative = address.lstrip("/")
    return f"{relative}index.html" if address.endswith("/") else relative


def _committed_file(root: Path, address: str) -> str | None:
    path = root / output_path(address)
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()
