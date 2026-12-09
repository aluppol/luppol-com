from dataclasses import dataclass


class BuildError(Exception):
    pass


@dataclass(frozen=True)
class LanguageFile:
    path: str
    texts: dict[str, str]


@dataclass(frozen=True)
class Template:
    path: str
    text: str


@dataclass(frozen=True)
class Site:
    pages: dict[str, str]
    warnings: tuple[str, ...]
