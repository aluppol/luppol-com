import ast
import io
import tokenize
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent
CHECKED_PATHS = ("build.py", "sitegen", "tests", "tools")
MAX_FUNCTION_LINES = 30
MAX_CALL_DEPTH = 3
DOCSTRING_OWNERS = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
VAGUE_NAMES = frozenset({"data", "result", "item", "val", "info", "obj", "temp"})
MUTATING_METHODS = frozenset(
    {
        "append",
        "extend",
        "insert",
        "update",
        "add",
        "setdefault",
        "pop",
        "popitem",
        "remove",
        "discard",
        "clear",
        "sort",
        "reverse",
    }
)


class HouseRulesTest(unittest.TestCase):
    def test_the_rules_see_the_generator_its_tests_and_its_tools(self) -> None:
        files = {path.relative_to(REPOSITORY).as_posix() for path in python_files()}
        self.assertTrue(
            {"build.py", "sitegen/site.py", "tests/test_house_rules.py", "tools/shared_files.py"} <= files
        )

    def test_no_comments(self) -> None:
        self.assertEqual([], [problem for path in python_files() for problem in comments(path)])

    def test_no_docstrings(self) -> None:
        self.assertEqual([], [problem for path in python_files() for problem in docstrings(path)])

    def test_functions_of_at_most_30_lines(self) -> None:
        self.assertEqual([], [problem for path in python_files() for problem in long_functions(path)])

    def test_at_most_3_levels_of_calls_inside_a_module(self) -> None:
        self.assertEqual([], [problem for path in python_files() for problem in deep_call_chains(path)])

    def test_no_output_arguments(self) -> None:
        self.assertEqual([], [problem for path in python_files() for problem in output_arguments(path)])

    def test_no_boolean_parameters(self) -> None:
        self.assertEqual([], [problem for path in python_files() for problem in boolean_parameters(path)])

    def test_no_vague_names(self) -> None:
        self.assertEqual([], [problem for path in python_files() for problem in vague_names(path)])


def python_files() -> list[Path]:
    return sorted(path for name in CHECKED_PATHS for path in _python_files_under(REPOSITORY / name))


def comments(path: Path) -> list[str]:
    tokens = tokenize.generate_tokens(io.StringIO(path.read_text(encoding="utf-8")).readline)
    return [
        f"{_relative(path)}:{token.start[0]}: comment" for token in tokens if token.type == tokenize.COMMENT
    ]


def docstrings(path: Path) -> list[str]:
    owners = [node for node in ast.walk(_tree(path)) if isinstance(node, DOCSTRING_OWNERS)]
    found = [node for node in owners if ast.get_docstring(node, clean=False) is not None]
    return [f"{_relative(path)}:{getattr(node, 'lineno', 1)}: docstring" for node in found]


def long_functions(path: Path) -> list[str]:
    functions = [node for node in ast.walk(_tree(path)) if isinstance(node, FUNCTIONS)]
    lengths = [(node, node.end_lineno - node.lineno + 1) for node in functions]
    return [
        f"{_relative(path)}:{node.lineno}: {node.name} has {length} lines"
        for node, length in lengths
        if length > MAX_FUNCTION_LINES
    ]


def deep_call_chains(path: Path) -> list[str]:
    graph = _call_graph(_tree(path))
    chains = [_longest_chain(graph, name, ()) for name in sorted(graph)]
    return [f"{_relative(path)}: {' -> '.join(chain)}" for chain in chains if len(chain) > MAX_CALL_DEPTH]


def output_arguments(path: Path) -> list[str]:
    functions = [node for node in ast.walk(_tree(path)) if isinstance(node, FUNCTIONS)]
    found = [
        (node, name) for node in functions for name in sorted(_mutated_names(node) & _parameter_names(node))
    ]
    return [
        f"{_relative(path)}:{node.lineno}: {node.name} changes its argument {name}" for node, name in found
    ]


def boolean_parameters(path: Path) -> list[str]:
    signatures = [node for node in ast.walk(_tree(path)) if isinstance(node, ast.arguments)]
    parameters = [
        parameter
        for signature in signatures
        for parameter in signature.posonlyargs + signature.args + signature.kwonlyargs
    ]
    defaults = [
        default
        for signature in signatures
        for default in signature.defaults + signature.kw_defaults
        if default
    ]
    annotated = [
        parameter
        for parameter in parameters
        if isinstance(parameter.annotation, ast.Name) and parameter.annotation.id == "bool"
    ]
    switched = [
        default
        for default in defaults
        if isinstance(default, ast.Constant) and isinstance(default.value, bool)
    ]
    return [f"{_relative(path)}:{node.lineno}: boolean parameter" for node in annotated + switched]


def vague_names(path: Path) -> list[str]:
    nodes = list(ast.walk(_tree(path)))
    named = [(node.lineno, node.id) for node in nodes if isinstance(node, ast.Name)]
    named += [(node.lineno, node.arg) for node in nodes if isinstance(node, ast.arg)]
    named += [(node.lineno, node.name) for node in nodes if isinstance(node, FUNCTIONS)]
    return [f"{_relative(path)}:{line}: vague name {name}" for line, name in named if name in VAGUE_NAMES]


def _python_files_under(path: Path) -> list[Path]:
    return [path] if path.is_file() else sorted(path.rglob("*.py"))


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _relative(path: Path) -> str:
    return path.relative_to(REPOSITORY).as_posix()


def _call_graph(tree: ast.Module) -> dict[str, set[str]]:
    functions = {node.name: node for node in tree.body if isinstance(node, FUNCTIONS)}
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
    methods = {
        f"{owner.name}.{node.name}": node
        for owner in classes
        for node in owner.body
        if isinstance(node, FUNCTIONS)
    }
    graph = {}
    for name, node in {**functions, **methods}.items():
        owner = name.rpartition(".")[0]
        called = [call.func for call in ast.walk(node) if isinstance(call, ast.Call)]
        by_name = {
            function.id for function in called if isinstance(function, ast.Name) and function.id in functions
        }
        through_self = {
            f"{owner}.{function.attr}"
            for function in called
            if isinstance(function, ast.Attribute)
            and isinstance(function.value, ast.Name)
            and function.value.id == "self"
        }
        graph[name] = by_name | (through_self & methods.keys())
    return graph


def _longest_chain(graph: dict[str, set[str]], name: str, before: tuple[str, ...]) -> list[str]:
    chain = (*before, name)
    longer = [_longest_chain(graph, callee, chain) for callee in sorted(graph[name]) if callee not in chain]
    return [name, *max(longer, key=len, default=[])]


def _mutated_names(function: ast.AST) -> set[str]:
    nodes = list(ast.walk(function))
    stored = {
        node.value.id
        for node in nodes
        if isinstance(node, (ast.Subscript, ast.Attribute))
        and isinstance(node.ctx, (ast.Store, ast.Del))
        and isinstance(node.value, ast.Name)
    }
    calls = [
        node.func for node in nodes if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    ]
    changed = {
        call.value.id for call in calls if call.attr in MUTATING_METHODS and isinstance(call.value, ast.Name)
    }
    return (stored | changed) - {"self"}


def _parameter_names(function: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    signature = function.args
    parameters = (
        signature.posonlyargs + signature.args + signature.kwonlyargs + [signature.vararg, signature.kwarg]
    )
    return {parameter.arg for parameter in parameters if parameter}
