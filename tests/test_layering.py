import ast
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent
EDGE_MODULES = ("sitegen.disk", "sitegen.cli")
SYSTEM_MODULES = ("pathlib", "os", "sys", "io", "shutil", "subprocess")
SYSTEM_CALLS = ("open", "print", "input", "exec", "eval", "__import__")


class LayeringTest(unittest.TestCase):
    def test_the_core_imports_no_edge_module_and_nothing_that_reaches_disk_process_or_terminal(self) -> None:
        core = [name for name in module_names("sitegen") if name not in EDGE_MODULES]
        self.assertTrue({"sitegen.site", "sitegen.texts", "sitegen.pages"} <= set(core))
        forbidden = (*EDGE_MODULES, *SYSTEM_MODULES, "tools")
        self.assertEqual(
            [],
            [
                f"{name} imports {imported}"
                for name in core
                for imported in forbidden_imports(name, forbidden)
            ],
        )

    def test_the_core_calls_no_builtin_that_reaches_disk_process_or_terminal(self) -> None:
        core = [name for name in module_names("sitegen") if name not in EDGE_MODULES]
        self.assertEqual(
            [],
            [
                f"{name} calls {called}"
                for name in core
                for called in called_names(name)
                if called in SYSTEM_CALLS
            ],
        )

    def test_the_generator_and_the_tools_do_not_import_each_other(self) -> None:
        generator = [
            f"{name} imports {imported}"
            for name in module_names("sitegen")
            for imported in forbidden_imports(name, ("tools",))
        ]
        tools = [
            f"{name} imports {imported}"
            for name in module_names("tools")
            for imported in forbidden_imports(name, ("sitegen",))
        ]
        self.assertEqual([], generator + tools)


def module_names(package: str) -> list[str]:
    return sorted(
        f"{package}.{path.stem}" for path in (REPOSITORY / package).glob("*.py") if path.stem != "__init__"
    )


def forbidden_imports(module: str, forbidden: tuple[str, ...]) -> list[str]:
    return [
        name
        for name in imported_names(module)
        if any(name == banned or name.startswith(f"{banned}.") for banned in forbidden)
    ]


def imported_names(module: str) -> list[str]:
    tree = ast.parse((REPOSITORY / f"{module.replace('.', '/')}.py").read_text(encoding="utf-8"))
    plain = [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
    sources = [node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    named = [f"{node.module}.{alias.name}" for node in sources for alias in node.names]
    return plain + [str(node.module) for node in sources] + named


def called_names(module: str) -> list[str]:
    tree = ast.parse((REPOSITORY / f"{module.replace('.', '/')}.py").read_text(encoding="utf-8"))
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    return [call.func.id for call in calls if isinstance(call.func, ast.Name)]
