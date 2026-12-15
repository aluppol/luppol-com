import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sitegen.cli import main

REPOSITORY = Path(__file__).resolve().parent.parent

SITE_FILES = {
    "CNAME": "example.org\n",
    "src/index.html": '<html lang="{{@lang}}">\n<title>{{home.title}}</title>\n{{@switcher}}\n</html>\n',
    "i18n/en.json": json.dumps(
        {"language": {"name": "English", "switcher": "Language"}, "home": {"title": "Home"}}
    ),
    "i18n/ru.json": json.dumps(
        {"language": {"name": "Русский", "switcher": "Язык"}, "home": {"title": "Главная"}}
    ),
}
FILES = ("index.html", "ru/index.html", "sitemap.xml", "robots.txt")


class CommandLineTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name, text in SITE_FILES.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")

    def test_write_creates_the_pages_and_reports_the_counts(self) -> None:
        code, out, err = self.run_build()
        self.assertEqual((0, "build.py: 4 files, 4 written, 0 unchanged\n", ""), (code, out, err))
        russian_page = (self.root / "ru/index.html").read_text(encoding="utf-8")
        self.assertIn("<title>Главная</title>", russian_page)

    def test_a_second_write_changes_nothing(self) -> None:
        self.run_build()
        times = [(self.root / page).stat().st_mtime_ns for page in FILES]
        code, out, _ = self.run_build()
        self.assertEqual((0, "build.py: 4 files, 0 written, 4 unchanged\n"), (code, out))
        self.assertEqual(times, [(self.root / page).stat().st_mtime_ns for page in FILES])

    def test_check_passes_on_fresh_pages(self) -> None:
        self.run_build()
        self.assertEqual(
            (0, "build.py --check: all 4 files match the sources\n", ""), self.run_build("--check")
        )

    def test_check_fails_on_a_stale_page(self) -> None:
        self.run_build()
        (self.root / "ru/index.html").write_text("edited by hand\n", encoding="utf-8")
        code, _, err = self.run_build("--check")
        self.assertEqual(1, code)
        self.assertIn("build.py --check: ru/index.html is not what the sources produce\n", err)

    def test_check_fails_on_a_missing_page(self) -> None:
        self.run_build()
        (self.root / "index.html").unlink()
        code, _, err = self.run_build("--check")
        self.assertEqual(1, code)
        self.assertTrue(err.startswith("build.py --check: index.html is not what the sources produce\n"))

    def test_check_fails_on_a_stray_page_under_a_language_folder(self) -> None:
        self.run_build()
        (self.root / "ru/old").mkdir()
        (self.root / "ru/old/index.html").write_text("left over\n", encoding="utf-8")
        code, _, err = self.run_build("--check")
        self.assertEqual(1, code)
        self.assertIn("build.py --check: ru/old/index.html is not produced by any source\n", err)

    def test_an_unknown_argument_exits_2_and_writes_nothing(self) -> None:
        code, out, err = self.run_build("--force")
        self.assertEqual((2, ""), (code, out))
        self.assertIn("usage: python3 build.py [--check]", err)
        self.assertFalse((self.root / "index.html").exists())

    def test_a_build_error_exits_1_and_writes_nothing(self) -> None:
        (self.root / "i18n/ru.json").write_text('{"home": {"title": "Главная"}}', encoding="utf-8")
        code, out, err = self.run_build()
        self.assertEqual((1, ""), (code, out))
        self.assertIn("i18n/ru.json: missing key 'language.name'", err)
        self.assertEqual([], [page for page in FILES if (self.root / page).exists()])

    def test_build_py_passes_the_exit_code_to_the_process(self) -> None:
        completed = subprocess.run(
            [sys.executable, "build.py", "--force"],
            cwd=REPOSITORY,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(2, completed.returncode)
        self.assertIn("usage: python3 build.py [--check]", completed.stderr)

    def run_build(self, *arguments: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(self.root, arguments)
        return code, out.getvalue(), err.getvalue()
