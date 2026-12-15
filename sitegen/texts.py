import json
import re
from collections import Counter
from collections.abc import Iterator

from sitegen.markup import PLACEHOLDER
from sitegen.model import BuildError, LanguageFile
from sitegen.settings import TEXT_VARIABLES

JsonGroup = tuple[tuple[str, object], ...]


def parse_language_file(path: str, source: str) -> LanguageFile:
    entries = list(_entries(_json_group(path, source), ""))
    _refuse_repeated_keys(path, [key for key, _ in entries])
    texts = {key: _checked_text(path, key, value) for key, value in entries if not isinstance(value, tuple)}
    return LanguageFile(path, texts)


def expand_text(language_file: LanguageFile, key: str) -> str:
    return _expanded(language_file, key, ())


def _json_group(path: str, source: str) -> JsonGroup:
    try:
        tree = json.loads(source, object_pairs_hook=tuple)
    except json.JSONDecodeError as error:
        raise BuildError(
            f"{path}: invalid JSON, line {error.lineno} column {error.colno}: {error.msg}"
        ) from None
    if not isinstance(tree, tuple):
        raise BuildError(f"{path}: must be a JSON object of texts")
    return tree


def _entries(group: JsonGroup, trail: str) -> Iterator[tuple[str, object]]:
    for name, value in group:
        key = f"{trail}{name}"
        yield key, value
        if isinstance(value, tuple):
            yield from _entries(value, f"{key}.")


def _refuse_repeated_keys(path: str, keys: list[str]) -> None:
    repeated = [key for key, count in Counter(keys).items() if count > 1]
    if repeated:
        raise BuildError("\n".join(f"{path}: key '{key}' appears more than once" for key in repeated))


def _checked_text(path: str, key: str, value: object) -> str:
    if not isinstance(value, str):
        raise BuildError(f"{path}: '{key}' must be text or a group of texts")
    if not value.strip():
        raise BuildError(f"{path}: '{key}' is empty")
    return value


def _expanded(language_file: LanguageFile, key: str, chain: tuple[str, ...]) -> str:
    if key in chain:
        raise BuildError(
            f"{language_file.path}: '{key}' refers to itself through {' -> '.join((*chain, key))}"
        )
    if key not in language_file.texts:
        raise BuildError(_missing_key_message(language_file.path, key, chain))
    inner_chain = (*chain, key)
    return PLACEHOLDER.sub(
        lambda match: _expanded_placeholder(language_file, match, inner_chain), language_file.texts[key]
    )


def _expanded_placeholder(language_file: LanguageFile, match: re.Match[str], chain: tuple[str, ...]) -> str:
    name = match.group(1)
    if name in TEXT_VARIABLES:
        return match.group(0)
    if name.startswith("@"):
        allowed = ", ".join(TEXT_VARIABLES)
        raise BuildError(f"{language_file.path}: '{chain[-1]}' uses {name}; a text may use only {allowed}")
    return _expanded(language_file, name, chain)


def _missing_key_message(path: str, key: str, chain: tuple[str, ...]) -> str:
    if chain:
        return f"{path}: missing key '{key}' (used by '{chain[-1]}')"
    return f"{path}: missing key '{key}'"
