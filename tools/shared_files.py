import sys
from pathlib import Path

SHARED_PATHS = ("build.py", "sitegen", "tests", "tools", "styles.css", "_config.yml", ".gitignore")
IGNORED_NAMES = frozenset({"__pycache__", ".DS_Store"})
USAGE = "usage: python3 tools/shared_files.py <folder of the other checkout>"


def main(here: Path, arguments: list[str]) -> int:
    if len(arguments) != 1 or not Path(arguments[0]).is_dir():
        print(USAGE, file=sys.stderr)
        return 2
    differences = shared_file_differences(here, Path(arguments[0]))
    for difference in differences:
        print(difference, file=sys.stderr)
    print(f"shared files: {len(shared_files(here))} here, {len(differences)} differ from {arguments[0]}")
    return 1 if differences else 0


def shared_file_differences(here: Path, other: Path) -> list[str]:
    paths = sorted(shared_files(here) | shared_files(other))
    return [
        _difference(path, here, other) for path in paths if _content(here / path) != _content(other / path)
    ]


def shared_files(root: Path) -> set[str]:
    files = [root / name for name in SHARED_PATHS if (root / name).is_file()]
    folders = [root / name for name in SHARED_PATHS if (root / name).is_dir()]
    inside = [path for folder in folders for path in folder.rglob("*") if path.is_file()]
    kept = [path for path in inside if not IGNORED_NAMES.intersection(path.relative_to(root).parts)]
    return {path.relative_to(root).as_posix() for path in files + kept}


def _content(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() else None


def _difference(path: str, here: Path, other: Path) -> str:
    if not (other / path).is_file():
        return f"{path}: missing in {other}"
    if not (here / path).is_file():
        return f"{path}: missing in {here}"
    return f"{path}: differs"


if __name__ == "__main__":
    sys.exit(main(Path(__file__).resolve().parent.parent, sys.argv[1:]))
