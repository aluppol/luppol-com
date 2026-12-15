import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from tools.shared_files import SHARED_PATHS, main, shared_file_differences

REPOSITORY = Path(__file__).resolve().parent.parent

CHECKOUT_FILES = {
    "build.py": "entry point\n",
    "sitegen/site.py": "generator\n",
    "tests/test_site.py": "tests\n",
    "tools/shared_files.py": "tool\n",
    "styles.css": "body {}\n",
    "_config.yml": "exclude: []\n",
    ".gitignore": "context.md\n",
    "README.md": "this site\n",
}


class SharedFilesTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.here, self.other = Path(folder.name, "here"), Path(folder.name, "other")
        for root in (self.here, self.other):
            for name, text in CHECKOUT_FILES.items():
                self.put(root, name, text)

    def test_two_equal_checkouts_pass(self) -> None:
        code, out, err = self.compare(str(self.other))
        self.assertEqual((0, ""), (code, err))
        self.assertEqual(f"shared files: 7 here, 0 differ from {self.other}\n", out)

    def test_a_changed_file_is_named(self) -> None:
        self.put(self.other, "sitegen/site.py", "generator, edited\n")
        code, _, err = self.compare(str(self.other))
        self.assertEqual((1, "sitegen/site.py: differs\n"), (code, err))

    def test_a_file_missing_on_one_side_is_named(self) -> None:
        (self.other / "styles.css").unlink()
        self.assertEqual(
            [f"styles.css: missing in {self.other}"], shared_file_differences(self.here, self.other)
        )

    def test_a_file_only_in_the_other_checkout_is_named(self) -> None:
        self.put(self.other, "sitegen/extra.py", "more\n")
        self.assertEqual(
            [f"sitegen/extra.py: missing in {self.here}"], shared_file_differences(self.here, self.other)
        )

    def test_files_outside_the_shared_paths_and_caches_do_not_count(self) -> None:
        self.put(self.other, "README.md", "the other site\n")
        self.put(self.other, "sitegen/__pycache__/site.cpython-311.pyc", "cache\n")
        self.put(self.other, "tests/.DS_Store", "finder\n")
        self.assertEqual([], shared_file_differences(self.here, self.other))

    def test_a_missing_folder_or_argument_exits_2(self) -> None:
        self.assertEqual(2, self.compare(str(self.here / "absent"))[0])
        self.assertEqual(2, self.compare()[0])
        self.assertEqual(2, self.compare(str(self.other), str(self.other))[0])

    def test_this_checkout_holds_every_shared_path(self) -> None:
        self.assertEqual([], [name for name in SHARED_PATHS if not (REPOSITORY / name).exists()])

    def compare(self, *arguments: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(self.here, list(arguments))
        return code, out.getvalue(), err.getvalue()

    def put(self, root: Path, name: str, text: str) -> None:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
