from collections.abc import Iterator, Mapping, Sequence

from sitegen.blocks import alternates, switcher
from sitegen.checks import source_errors, unused_key_warnings
from sitegen.model import BuildError, LanguageFile, Site, Template
from sitegen.pages import PageSource, render_page
from sitegen.settings import (
    DEMO_QUERIES,
    DOMAIN_FILE,
    HOME_PAGE,
    LANGUAGES,
    NOT_FOUND_PAGE,
    PREFIXES,
    ROBOTS_ADDRESS,
    SITEMAP_ADDRESS,
    TEMPLATE_FOLDER,
    TEXT_FOLDER,
)
from sitegen.sitemap import robots, sitemap
from sitegen.texts import parse_language_file


def build_site(sources: Mapping[str, str]) -> Site:
    language_files = _language_files(sources)
    templates = _page_templates(sources)
    base = _base_address(sources)
    _refuse(source_errors(language_files, templates))
    pages = {address: render_page(page) for address, page in _page_sources(base, language_files, templates)}
    crawler_files = {
        SITEMAP_ADDRESS: sitemap(base, _folder_addresses(templates)),
        ROBOTS_ADDRESS: robots(base),
    }
    return Site({**pages, **crawler_files}, tuple(unused_key_warnings(language_files, templates)))


def _language_files(sources: Mapping[str, str]) -> dict[str, LanguageFile]:
    return {language: _language_file(sources, f"{TEXT_FOLDER}/{language}.json") for language in LANGUAGES}


def _language_file(sources: Mapping[str, str], path: str) -> LanguageFile:
    if path not in sources:
        raise BuildError(f"{path} is missing")
    return parse_language_file(path, sources[path])


def _page_templates(sources: Mapping[str, str]) -> list[Template]:
    templates = [Template(path, text) for path, text in sorted(sources.items()) if _is_page_template(path)]
    if not templates:
        raise BuildError(f"{TEMPLATE_FOLDER}/ has no page templates")
    return templates


def _is_page_template(path: str) -> bool:
    folder, _, name = path.rpartition("/")
    return folder == TEMPLATE_FOLDER and name.endswith(".html") and not name.startswith("_")


def _base_address(sources: Mapping[str, str]) -> str:
    domain = sources.get(DOMAIN_FILE, "").strip()
    if not domain:
        raise BuildError(f"{DOMAIN_FILE} is missing or empty")
    return f"https://{domain}"


def _refuse(errors: list[str]) -> None:
    if errors:
        raise BuildError("\n".join(errors))


def _page_sources(
    base: str, language_files: Mapping[str, LanguageFile], templates: Sequence[Template]
) -> Iterator[tuple[str, PageSource]]:
    for template in templates:
        address = _template_address(template)
        for language in LANGUAGES:
            variables = _page_variables(base, language_files, language, address)
            yield PREFIXES[language] + address, PageSource(template, language_files[language], variables)


def _template_address(template: Template) -> str:
    name = template.path.removeprefix(f"{TEMPLATE_FOLDER}/").removesuffix(".html")
    if name == HOME_PAGE:
        return "/"
    return f"/{name}.html" if name == NOT_FOUND_PAGE else f"/{name}/"


def _folder_addresses(templates: Sequence[Template]) -> list[str]:
    addresses = [_template_address(template) for template in templates]
    return [address for address in addresses if address.endswith("/")]


def _page_variables(
    base: str, language_files: Mapping[str, LanguageFile], language: str, address: str
) -> dict[str, str]:
    return {
        "@lang": language,
        "@prefix": PREFIXES[language],
        "@demo": DEMO_QUERIES[language],
        "@url": f"{base}{PREFIXES[language]}{address}",
        "@origin": base,
        "@alternates": alternates(base, address),
        "@switcher": switcher(language_files, language, address),
    }
