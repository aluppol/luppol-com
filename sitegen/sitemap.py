from collections.abc import Sequence

from sitegen.settings import LANGUAGES, PREFIXES, SITEMAP_ADDRESS

SITEMAP_START = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
)


def sitemap(base: str, addresses: Sequence[str]) -> str:
    entries = [_entry(base, address, language) for address in addresses for language in LANGUAGES]
    return "\n".join([SITEMAP_START, *entries, "</urlset>"]) + "\n"


def robots(base: str) -> str:
    return f"User-agent: *\nAllow: /\nSitemap: {base}{SITEMAP_ADDRESS}\n"


def _entry(base: str, address: str, language: str) -> str:
    links = [
        f'    <xhtml:link rel="alternate" hreflang="{other}" href="{base}{PREFIXES[other]}{address}"/>'
        for other in LANGUAGES
    ]
    default = f'    <xhtml:link rel="alternate" hreflang="x-default" href="{base}{address}"/>'
    location = f"    <loc>{base}{PREFIXES[language]}{address}</loc>"
    return "\n".join(["  <url>", location, *links, default, "  </url>"])
