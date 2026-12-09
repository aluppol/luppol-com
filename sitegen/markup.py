import re

PLACEHOLDER = re.compile(r"\{\{\s*(@?[A-Za-z0-9_.-]+)\s*\}\}")
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
BOLD = re.compile(r"\*\*(.+?)\*\*")
MARKUP = re.compile(r"\*\*|\[[^\]\n]+\]\([^)\s]+\)|\n")


def to_html(text: str) -> str:
    linked = LINK.sub(r'<a href="\2">\1</a>', escape(text))
    return BOLD.sub(r"<strong>\1</strong>", linked).replace("\n", "<br>")


def escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def has_markup(text: str) -> bool:
    return MARKUP.search(text) is not None


def link_addresses(text: str) -> list[str]:
    return sorted(address for _, address in LINK.findall(text))


def key_names(text: str) -> list[str]:
    return [name for name in PLACEHOLDER.findall(text) if not name.startswith("@")]


def variable_names(text: str) -> list[str]:
    return [name for name in PLACEHOLDER.findall(text) if name.startswith("@")]
