from collections.abc import Mapping

from sitegen.markup import escape
from sitegen.model import LanguageFile
from sitegen.settings import LANGUAGE_NAME_KEY, LANGUAGES, PREFIXES, SWITCHER_LABEL_KEY

US_FLAG_HEIGHT, US_FLAG_WIDTH = 26, 39
US_CANTON_WIDTH, US_CANTON_HEIGHT = 0.76 * US_FLAG_HEIGHT, 14
US_STAR_STEP_X, US_STAR_STEP_Y = US_CANTON_WIDTH / 12, US_CANTON_HEIGHT / 10
US_STRIPES = "M0 0h39v2H0z" + "m0 4h39v2H0z" * 6
US_STAR = '<path id="flag-us-s" fill="#fff" d="M0-.8l.47 1.447-1.231-.894h1.522l-1.231.894z"/>'
RUSSIAN_STRIPES = (
    '<path fill="#fff" d="M0 0h9v2H0z"/><path fill="#0039a6" d="M0 2h9v2H0z"/>'
    '<path fill="#d52b1e" d="M0 4h9v2H0z"/>'
)


def alternates(base: str, address: str) -> str:
    links = [
        f'<link rel="alternate" hreflang="{language}" href="{base}{PREFIXES[language]}{address}">'
        for language in LANGUAGES
    ]
    return "\n".join([*links, f'<link rel="alternate" hreflang="x-default" href="{base}{address}">'])


def switcher(language_files: Mapping[str, LanguageFile], current: str, address: str) -> str:
    label = escape(language_files[current].texts[SWITCHER_LABEL_KEY])
    links = [_switcher_link(language_files[language], language, current, address) for language in LANGUAGES]
    return "\n".join([f'<nav class="lang" aria-label="{label}">', *links, "</nav>"])


def _switcher_link(language_file: LanguageFile, language: str, current: str, address: str) -> str:
    name = escape(language_file.texts[LANGUAGE_NAME_KEY])
    current_mark = ' aria-current="true"' if language == current else ""
    return (
        f'  <a href="{PREFIXES[language]}{address}" hreflang="{language}" lang="{language}" title="{name}"'
        f'{current_mark}>{FLAGS[language]}<span class="visually-hidden">{name}</span></a>'
    )


def _us_flag() -> str:
    return _flag_svg(
        US_FLAG_WIDTH,
        US_FLAG_HEIGHT,
        f'<path fill="#fff" d="M0 0h{US_FLAG_WIDTH}v{US_FLAG_HEIGHT}H0z"/>'
        f'<path fill="#b22234" d="{US_STRIPES}"/>'
        f'<path fill="#3c3b6e" d="M0 0h{_number(US_CANTON_WIDTH)}v{US_CANTON_HEIGHT}H0z"/>'
        f'<defs>{US_STAR}<g id="flag-us-r6">{_us_star_row((1, 3, 5, 7, 9, 11))}</g>'
        f'<g id="flag-us-r5">{_us_star_row((2, 4, 6, 8, 10))}</g></defs>'
        + "".join(
            f'<use href="#flag-us-r{6 if row % 2 else 5}" y="{_number(US_STAR_STEP_Y * row)}"/>'
            for row in range(1, 10)
        ),
    )


def _us_star_row(columns: tuple[int, ...]) -> str:
    return "".join(f'<use href="#flag-us-s" x="{_number(US_STAR_STEP_X * column)}"/>' for column in columns)


def _number(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _flag_svg(width: int, height: int, drawing: str) -> str:
    return (
        f'<svg class="flag" viewBox="0 0 {width} {height}" width="24" height="16" aria-hidden="true"'
        f' focusable="false">{drawing}</svg>'
    )


FLAGS = {"en": _us_flag(), "ru": _flag_svg(9, 6, RUSSIAN_STRIPES)}
