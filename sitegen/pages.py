import re
from collections.abc import Mapping
from dataclasses import dataclass

from sitegen.markup import PLACEHOLDER, escape, has_markup, to_html
from sitegen.model import BuildError, LanguageFile, Template
from sitegen.settings import TEXT_VARIABLES
from sitegen.texts import expand_text


@dataclass(frozen=True)
class PageSource:
    template: Template
    language_file: LanguageFile
    variables: Mapping[str, str]


def render_page(page: PageSource) -> str:
    return PLACEHOLDER.sub(lambda match: _placeholder_html(page, match), page.template.text)


def _placeholder_html(page: PageSource, match: re.Match[str]) -> str:
    name = match.group(1)
    if name.startswith("@"):
        return _indented_block(page.template.text, match.start(), page.variables[name])
    expanded = expand_text(page.language_file, name)
    text = PLACEHOLDER.sub(lambda variable: _text_variable(page.variables, variable), expanded)
    if _is_plain_context(page.template.text, match.start()):
        return _plain_text(page, name, text)
    return to_html(text)


def _indented_block(template: str, position: int, block: str) -> str:
    indent = template[template.rfind("\n", 0, position) + 1 : position]
    return block if indent.strip() else block.replace("\n", "\n" + indent)


def _text_variable(variables: Mapping[str, str], match: re.Match[str]) -> str:
    name = match.group(1)
    return variables[name] if name in TEXT_VARIABLES else match.group(0)


def _is_plain_context(template: str, position: int) -> bool:
    before = template[:position]
    inside_a_tag = before.rfind("<") > before.rfind(">")
    return inside_a_tag or before.rfind("<title>") > before.rfind("</title>")


def _plain_text(page: PageSource, key: str, text: str) -> str:
    if has_markup(text):
        raise BuildError(
            f"{page.language_file.path}: '{key}' goes into an attribute or <title> in {page.template.path}, "
            "so it must be plain text (no **bold**, [links](...) or line breaks)"
        )
    return escape(text)
