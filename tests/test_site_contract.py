import difflib
import json
import unittest

from sitegen.model import BuildError
from sitegen.site import build_site

ABSENT = object()

INDEX_TEMPLATE = """<!doctype html>
<html lang="{{@lang}}">
<head>
<title>{{home.title}}</title>
<meta name="description" content="{{home.description}}">
{{@alternates}}
</head>
<body>
<header>
  <a href="{{@prefix}}/">{{site.brand}}</a>
  {{@switcher}}
</header>
<p>{{home.text}}</p>
<a href="https://demo.example.org/{{@demo}}">{{site.demo}}</a>
</body>
</html>
"""

NOTES_TEMPLATE = """<!doctype html>
<html lang="{{@lang}}">
<head>
<title>{{notes.title}}</title>
{{@alternates}}
</head>
<p>{{notes.text}}</p>
</html>
"""

BASE_TEXTS = {
    "en": {
        "language": {"name": "English", "switcher": "Language"},
        "site": {"brand": "Example", "demo": "Demo"},
        "home": {"title": "Home", "description": "A small site", "text": "Hello"},
        "notes": {"title": "Notes", "text": "Some notes"},
    },
    "ru": {
        "language": {"name": "Русский", "switcher": "Язык"},
        "site": {"brand": "Пример", "demo": "Демо"},
        "home": {
            "title": "Главная",
            "description": "Маленький сайт",
            "text": "Привет",
        },
        "notes": {"title": "Заметки", "text": "Несколько заметок"},
    },
}

US_FLAG = (
    '<svg class="flag" viewBox="0 0 39 26" width="24" height="16" aria-hidden="true" focusable="false">'
    '<path fill="#fff" d="M0 0h39v26H0z"/><path fill="#b22234" d="M0 0h39v2H0zm0 4h39v2H0zm0 4h39v2H0z'
    'm0 4h39v2H0zm0 4h39v2H0zm0 4h39v2H0zm0 4h39v2H0z"/><path fill="#3c3b6e" d="M0 0h19.76v14H0z"/>'
    '<defs><path id="flag-us-s" fill="#fff" d="M0-.8l.47 1.447-1.231-.894h1.522l-1.231.894z"/>'
    '<g id="flag-us-r6"><use href="#flag-us-s" x="1.647"/><use href="#flag-us-s" x="4.94"/>'
    '<use href="#flag-us-s" x="8.233"/><use href="#flag-us-s" x="11.527"/><use href="#flag-us-s" x="14.82"/>'
    '<use href="#flag-us-s" x="18.113"/></g><g id="flag-us-r5"><use href="#flag-us-s" x="3.293"/>'
    '<use href="#flag-us-s" x="6.587"/><use href="#flag-us-s" x="9.88"/><use href="#flag-us-s" x="13.173"/>'
    '<use href="#flag-us-s" x="16.467"/></g></defs><use href="#flag-us-r6" y="1.4"/>'
    '<use href="#flag-us-r5" y="2.8"/><use href="#flag-us-r6" y="4.2"/><use href="#flag-us-r5" y="5.6"/>'
    '<use href="#flag-us-r6" y="7"/><use href="#flag-us-r5" y="8.4"/><use href="#flag-us-r6" y="9.8"/>'
    '<use href="#flag-us-r5" y="11.2"/><use href="#flag-us-r6" y="12.6"/></svg>'
)
RU_FLAG = (
    '<svg class="flag" viewBox="0 0 9 6" width="24" height="16" aria-hidden="true" focusable="false">'
    '<path fill="#fff" d="M0 0h9v2H0z"/><path fill="#0039a6" d="M0 2h9v2H0z"/>'
    '<path fill="#d52b1e" d="M0 4h9v2H0z"/></svg>'
)
EN_LINK = (
    f'<a href="/" hreflang="en" lang="en" title="English"{{mark}}>'
    f'{US_FLAG}<span class="visually-hidden">English</span></a>'
)
RU_LINK = (
    f'<a href="/ru/" hreflang="ru" lang="ru" title="Русский"{{mark}}>'
    f'{RU_FLAG}<span class="visually-hidden">Русский</span></a>'
)
CURRENT = ' aria-current="true"'

HOME_ALTERNATES = """<link rel="alternate" hreflang="en" href="https://example.org/">
<link rel="alternate" hreflang="ru" href="https://example.org/ru/">
<link rel="alternate" hreflang="x-default" href="https://example.org/">"""

NOTES_ALTERNATES = """<link rel="alternate" hreflang="en" href="https://example.org/notes/">
<link rel="alternate" hreflang="ru" href="https://example.org/ru/notes/">
<link rel="alternate" hreflang="x-default" href="https://example.org/notes/">"""

EN_HOME = f"""<!doctype html>
<html lang="en">
<head>
<title>Home</title>
<meta name="description" content="A small site">
{HOME_ALTERNATES}
</head>
<body>
<header>
  <a href="/">Example</a>
  <nav class="lang" aria-label="Language">
    {EN_LINK.format(mark=CURRENT)}
    {RU_LINK.format(mark="")}
  </nav>
</header>
<p>Hello</p>
<a href="https://demo.example.org/">Demo</a>
</body>
</html>
"""

RU_HOME = f"""<!doctype html>
<html lang="ru">
<head>
<title>Главная</title>
<meta name="description" content="Маленький сайт">
{HOME_ALTERNATES}
</head>
<body>
<header>
  <a href="/ru/">Пример</a>
  <nav class="lang" aria-label="Язык">
    {EN_LINK.format(mark="")}
    {RU_LINK.format(mark=CURRENT)}
  </nav>
</header>
<p>Привет</p>
<a href="https://demo.example.org/?lang=ru">Демо</a>
</body>
</html>
"""

EN_NOTES = f"""<!doctype html>
<html lang="en">
<head>
<title>Notes</title>
{NOTES_ALTERNATES}
</head>
<p>Some notes</p>
</html>
"""

RU_NOTES = f"""<!doctype html>
<html lang="ru">
<head>
<title>Заметки</title>
{NOTES_ALTERNATES}
</head>
<p>Несколько заметок</p>
</html>
"""

SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
  <url>
    <loc>https://example.org/</loc>
    <xhtml:link rel="alternate" hreflang="en" href="https://example.org/"/>
    <xhtml:link rel="alternate" hreflang="ru" href="https://example.org/ru/"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="https://example.org/"/>
  </url>
  <url>
    <loc>https://example.org/ru/</loc>
    <xhtml:link rel="alternate" hreflang="en" href="https://example.org/"/>
    <xhtml:link rel="alternate" hreflang="ru" href="https://example.org/ru/"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="https://example.org/"/>
  </url>
  <url>
    <loc>https://example.org/notes/</loc>
    <xhtml:link rel="alternate" hreflang="en" href="https://example.org/notes/"/>
    <xhtml:link rel="alternate" hreflang="ru" href="https://example.org/ru/notes/"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="https://example.org/notes/"/>
  </url>
  <url>
    <loc>https://example.org/ru/notes/</loc>
    <xhtml:link rel="alternate" hreflang="en" href="https://example.org/notes/"/>
    <xhtml:link rel="alternate" hreflang="ru" href="https://example.org/ru/notes/"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="https://example.org/notes/"/>
  </url>
</urlset>
"""

ABOUT_ENTRIES = """  <url>
    <loc>https://example.org/about/</loc>
    <xhtml:link rel="alternate" hreflang="en" href="https://example.org/about/"/>
    <xhtml:link rel="alternate" hreflang="ru" href="https://example.org/ru/about/"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="https://example.org/about/"/>
  </url>
  <url>
    <loc>https://example.org/ru/about/</loc>
    <xhtml:link rel="alternate" hreflang="en" href="https://example.org/about/"/>
    <xhtml:link rel="alternate" hreflang="ru" href="https://example.org/ru/about/"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="https://example.org/about/"/>
  </url>
"""

ROBOTS = """User-agent: *
Allow: /
Sitemap: https://example.org/sitemap.xml
"""

CASES = [
    {"id": "the base site: the default language at the root, the other under /ru/"},
    {
        "id": "**bold** becomes strong text",
        "change_texts": {"en": {"home.text": "Hello, **world**"}},
        "expect_changes": {"/": {"<p>Hello</p>": "<p>Hello, <strong>world</strong></p>"}},
    },
    {
        "id": "[text](address) becomes a link",
        "change_texts": {
            "en": {"home.text": "Read [the notes](https://example.org/notes/)"},
            "ru": {"home.text": "Читайте [заметки](https://example.org/notes/)"},
        },
        "expect_changes": {
            "/": {"<p>Hello</p>": '<p>Read <a href="https://example.org/notes/">the notes</a></p>'},
            "/ru/": {
                "<p>Привет</p>": '<p>Читайте <a href="https://example.org/notes/">заметки</a></p>',
            },
        },
    },
    {
        "id": "a line break becomes <br>",
        "change_texts": {"en": {"home.text": "Hello\nworld"}},
        "expect_changes": {"/": {"<p>Hello</p>": "<p>Hello<br>world</p>"}},
    },
    {
        "id": "a soft hyphen stays in the text and in the title",
        "change_texts": {"ru": {"home.text": "При\u00adвет", "home.title": "Глав\u00adная"}},
        "expect_changes": {
            "/ru/": {
                "<p>Привет</p>": "<p>При\u00adвет</p>",
                "<title>Главная</title>": "<title>Глав\u00adная</title>",
            }
        },
    },
    {
        "id": "{{other.key}} inserts another text of the same language, which then counts as used",
        "change_texts": {
            "en": {"home.text": "Hello from {{site.owner}}", "site.owner": "Ann"},
            "ru": {"home.text": "Привет от {{site.owner}}", "site.owner": "Анны"},
        },
        "expect_changes": {
            "/": {"<p>Hello</p>": "<p>Hello from Ann</p>"},
            "/ru/": {"<p>Привет</p>": "<p>Привет от Анны</p>"},
        },
    },
    {
        "id": "{{@prefix}} keeps a link to this site in the reader's language",
        "change_texts": {
            "en": {"home.text": "[Notes]({{@prefix}}/notes/)"},
            "ru": {"home.text": "[Заметки]({{@prefix}}/notes/)"},
        },
        "expect_changes": {
            "/": {"<p>Hello</p>": '<p><a href="/notes/">Notes</a></p>'},
            "/ru/": {"<p>Привет</p>": '<p><a href="/ru/notes/">Заметки</a></p>'},
        },
    },
    {
        "id": "{{@demo}} adds ?lang=<code> to a demo link outside the default language",
        "change_texts": {
            "en": {"home.text": "[Try it](https://demo.example.org/{{@demo}})"},
            "ru": {"home.text": "[Попробуйте](https://demo.example.org/{{@demo}})"},
        },
        "expect_changes": {
            "/": {"<p>Hello</p>": '<p><a href="https://demo.example.org/">Try it</a></p>'},
            "/ru/": {
                "<p>Привет</p>": '<p><a href="https://demo.example.org/?lang=ru">Попробуйте</a></p>',
            },
        },
    },
    {
        "id": "{{@lang}} is the code of the page's language",
        "change_texts": {"en": {"home.text": "Code: {{@lang}}"}, "ru": {"home.text": "Код: {{@lang}}"}},
        "expect_changes": {
            "/": {"<p>Hello</p>": "<p>Code: en</p>"},
            "/ru/": {"<p>Привет</p>": "<p>Код: ru</p>"},
        },
    },
    {
        "id": "&, <, > and quotes are escaped in the body and in attributes",
        "change_texts": {"en": {"home.text": 'Tom & "Jerry" <3', "home.description": 'Tom & "Jerry"'}},
        "expect_changes": {
            "/": {
                "<p>Hello</p>": "<p>Tom &amp; &quot;Jerry&quot; &lt;3</p>",
                'content="A small site"': 'content="Tom &amp; &quot;Jerry&quot;"',
            }
        },
    },
    {
        "id": "spaces inside the braces of a placeholder are allowed",
        "change_files": {"src/notes.html": NOTES_TEMPLATE.replace("{{notes.text}}", "{{ notes.text }}")},
    },
    {
        "id": "a new template is a page at /<name>/ and /ru/<name>/",
        "change_files": {"src/about.html": "<p>{{notes.text}}</p>\n"},
        "expect_changes": {
            "/sitemap.xml": {
                "  <url>\n    <loc>https://example.org/</loc>": ABOUT_ENTRIES
                + "  <url>\n    <loc>https://example.org/</loc>"
            }
        },
        "expect_new_pages": {
            "/about/": "<p>Some notes</p>\n",
            "/ru/about/": "<p>Несколько заметок</p>\n",
        },
    },
    {
        "id": "a template whose name starts with _ is not a page",
        "change_files": {"src/_part.html": "<p>{{notes.text}}</p>\n"},
    },
    {
        "id": "the alternates are absolute addresses on the domain in CNAME",
        "change_files": {"CNAME": "example.net\n"},
        "expect_changes": {
            "/": {"https://example.org/": "https://example.net/"},
            "/ru/": {"https://example.org/": "https://example.net/"},
            "/notes/": {"https://example.org/": "https://example.net/"},
            "/ru/notes/": {"https://example.org/": "https://example.net/"},
            "/sitemap.xml": {"https://example.org/": "https://example.net/"},
            "/robots.txt": {"https://example.org/": "https://example.net/"},
        },
    },
    {
        "id": "the switcher names every language in that language's own words and marks the current one",
        "change_texts": {"en": {"language.name": "English & more"}},
        "expect_changes": {
            "/": {
                'title="English"': 'title="English &amp; more"',
                ">English</span>": ">English &amp; more</span>",
            },
            "/ru/": {
                'title="English"': 'title="English &amp; more"',
                ">English</span>": ">English &amp; more</span>",
            },
        },
    },
    {
        "id": "a multi-line block takes the indentation of its placeholder",
        "change_files": {"src/index.html": INDEX_TEMPLATE.replace("  {{@switcher}}", "      {{@switcher}}")},
        "expect_changes": {
            "/": {
                "  <nav class": "      <nav class",
                "    <a href=": "        <a href=",
                "  </nav>": "      </nav>",
            },
            "/ru/": {
                "  <nav class": "      <nav class",
                "    <a href=": "        <a href=",
                "  </nav>": "      </nav>",
            },
        },
    },
    {
        "id": "a multi-line block after other text on its line is not indented",
        "change_files": {
            "src/index.html": INDEX_TEMPLATE.replace("  {{@switcher}}", "  <div>{{@switcher}}</div>")
        },
        "expect_changes": {
            "/": {
                "  <nav class": "  <div><nav class",
                "    <a href=": "  <a href=",
                "  </nav>": "</nav></div>",
            },
            "/ru/": {
                "  <nav class": "  <div><nav class",
                "    <a href=": "  <a href=",
                "  </nav>": "</nav></div>",
            },
        },
    },
    {
        "id": "the page named 404 is a file in every language, without alternates, and not in the sitemap",
        "change_files": {
            "src/404.html": '<html lang="{{@lang}}">\n{{@switcher}}\n<p>{{notes.text}}</p>\n</html>\n'
        },
        "expect_new_pages": {
            "/404.html": f"""<html lang="en">
<nav class="lang" aria-label="Language">
  {EN_LINK.format(mark=CURRENT).replace('href="/"', 'href="/404.html"')}
  {RU_LINK.format(mark="").replace('href="/ru/"', 'href="/ru/404.html"')}
</nav>
<p>Some notes</p>
</html>
""",
            "/ru/404.html": f"""<html lang="ru">
<nav class="lang" aria-label="Язык">
  {EN_LINK.format(mark="").replace('href="/"', 'href="/404.html"')}
  {RU_LINK.format(mark=CURRENT).replace('href="/ru/"', 'href="/ru/404.html"')}
</nav>
<p>Несколько заметок</p>
</html>
""",
        },
    },
    {
        "id": "{{@url}} is the page's own absolute address and {{@origin}} the site's",
        "change_files": {
            "src/notes.html": NOTES_TEMPLATE.replace(
                "</head>",
                '<link rel="canonical" href="{{@url}}">\n<meta content="{{@origin}}/og.png">\n</head>',
            )
        },
        "expect_changes": {
            "/notes/": {
                "</head>": '<link rel="canonical" href="https://example.org/notes/">\n'
                '<meta content="https://example.org/og.png">\n</head>'
            },
            "/ru/notes/": {
                "</head>": '<link rel="canonical" href="https://example.org/ru/notes/">\n'
                '<meta content="https://example.org/og.png">\n</head>'
            },
        },
    },
    {
        "id": "a key no page uses is a warning, not an error",
        "change_texts": {"en": {"notes.spare": "Spare"}, "ru": {"notes.spare": "Запас"}},
        "expect_warnings": ["key 'notes.spare' is not used by any page"],
    },
    {
        "id": "refused: a key missing in one language",
        "change_texts": {"ru": {"home.text": ABSENT}},
        "expect_error": ["i18n/ru.json: missing key 'home.text' (present in i18n/en.json)"],
    },
    {
        "id": "refused: a key missing in every language",
        "change_files": {"src/notes.html": NOTES_TEMPLATE.replace("{{notes.text}}", "{{notes.missing}}")},
        "expect_error": ["src/notes.html: 'notes.missing' is missing in every language file"],
    },
    {
        "id": "refused: a key the language switcher needs is missing in every language",
        "change_texts": {"en": {"language.name": ABSENT}, "ru": {"language.name": ABSENT}},
        "expect_error": ["i18n/en.json, i18n/ru.json: missing key 'language.name'"],
    },
    {
        "id": "refused: a key that appears twice",
        "change_files": {"i18n/ru.json": '{"home": {"text": "Привет", "text": "Ещё раз"}}'},
        "expect_error": ["i18n/ru.json: key 'home.text' appears more than once"],
    },
    {
        "id": "refused: an empty text",
        "change_texts": {"en": {"home.text": "  "}},
        "expect_error": ["i18n/en.json: 'home.text' is empty"],
    },
    {
        "id": "refused: a value that is not text",
        "change_texts": {"en": {"home.text": 5}},
        "expect_error": ["i18n/en.json: 'home.text' must be text or a group of texts"],
    },
    {
        "id": "refused: invalid JSON, with its line and column",
        "change_files": {"i18n/ru.json": '{\n  "home": \n}'},
        "expect_error": ["i18n/ru.json: invalid JSON, line 3 column 1"],
    },
    {
        "id": "refused: a language file that is not a JSON object",
        "change_files": {"i18n/ru.json": "[]"},
        "expect_error": ["i18n/ru.json: must be a JSON object of texts"],
    },
    {
        "id": "refused: a missing language file",
        "change_files": {"i18n/ru.json": ABSENT},
        "expect_error": ["i18n/ru.json is missing"],
    },
    {
        "id": "refused: an unknown variable in a template",
        "change_files": {"src/notes.html": NOTES_TEMPLATE.replace("</html>", "{{@today}}\n</html>")},
        "expect_error": ["src/notes.html: unknown variable @today"],
    },
    {
        "id": "refused: an @ variable that only templates may use, inside a text",
        "change_texts": {"en": {"home.text": "{{@switcher}}"}},
        "expect_error": ["i18n/en.json: 'home.text' uses @switcher"],
    },
    {
        "id": "refused: a text that refers to itself through a chain",
        "change_texts": {"en": {"home.text": "{{notes.text}}", "notes.text": "See {{home.text}}"}},
        "expect_error": [
            "i18n/en.json: 'home.text' refers to itself through home.text -> notes.text -> home.text"
        ],
    },
    {
        "id": "refused: a reference to a key that does not exist",
        "change_texts": {"en": {"home.text": "{{site.missing}}"}},
        "expect_error": ["i18n/en.json: missing key 'site.missing' (used by 'home.text')"],
    },
    {
        "id": "refused: markup in an attribute",
        "change_texts": {"en": {"home.description": "A **small** site"}},
        "expect_error": [
            "i18n/en.json: 'home.description' goes into an attribute or <title> in src/index.html"
        ],
    },
    {
        "id": "refused: markup in the <title>",
        "change_texts": {"ru": {"home.title": "Глав\nная"}},
        "expect_error": ["i18n/ru.json: 'home.title' goes into an attribute or <title> in src/index.html"],
    },
    {
        "id": "refused: a text that links to other addresses than in the default language",
        "change_texts": {
            "en": {"home.text": "[Notes](https://example.org/en/)"},
            "ru": {"home.text": "[Заметки](https://example.org/ru/)"},
        },
        "expect_error": ["i18n/ru.json: 'home.text' must link to the same addresses as in i18n/en.json"],
    },
    {
        "id": "refused: no page templates",
        "change_files": {"src/index.html": ABSENT, "src/notes.html": ABSENT},
        "expect_error": ["src/ has no page templates"],
    },
    {
        "id": "refused: no CNAME",
        "change_files": {"CNAME": ABSENT},
        "expect_error": ["CNAME is missing or empty"],
    },
    {
        "id": "refused: every refusal is reported in one message",
        "change_texts": {"ru": {"home.text": ABSENT}},
        "change_files": {"src/notes.html": NOTES_TEMPLATE.replace("</html>", "{{@today}}\n</html>")},
        "expect_error": ["i18n/ru.json: missing key 'home.text'", "src/notes.html: unknown variable @today"],
    },
]


class SiteContractTest(unittest.TestCase):
    def test_every_case(self) -> None:
        for case in CASES:
            with self.subTest(case["id"]):
                actual, expected = _outcome(_sources(case)), _expected(case)
                mismatches = [
                    *_page_mismatches(actual["pages"], expected["pages"]),
                    *_warning_mismatches(actual["warnings"], expected["warnings"]),
                    *_error_mismatches(actual["error"], expected["error"]),
                ]
                if mismatches:
                    self.fail("\n".join(mismatches))


def _base_sources() -> dict[str, str]:
    return {
        "CNAME": "example.org\n",
        "src/index.html": INDEX_TEMPLATE,
        "src/notes.html": NOTES_TEMPLATE,
        "i18n/en.json": json.dumps(BASE_TEXTS["en"], ensure_ascii=False, indent=2),
        "i18n/ru.json": json.dumps(BASE_TEXTS["ru"], ensure_ascii=False, indent=2),
    }


def _base_expected() -> dict[str, object]:
    pages = {"/": EN_HOME, "/ru/": RU_HOME, "/notes/": EN_NOTES, "/ru/notes/": RU_NOTES}
    files = {**pages, "/sitemap.xml": SITEMAP, "/robots.txt": ROBOTS}
    return {"pages": files, "warnings": [], "error": None}


def _sources(case: dict) -> dict[str, str]:
    sources = _base_sources()
    for language, changes in case.get("change_texts", {}).items():
        path = f"i18n/{language}.json"
        sources[path] = _json_with_changes(sources[path], changes)
    sources.update(case.get("change_files", {}))
    return {path: text for path, text in sources.items() if text is not ABSENT}


def _outcome(sources: dict[str, str]) -> dict[str, object]:
    try:
        site = build_site(sources)
    except BuildError as error:
        return {"pages": {}, "warnings": [], "error": str(error)}
    return {"pages": site.files, "warnings": list(site.warnings), "error": None}


def _expected(case: dict) -> dict[str, object]:
    if "expect_error" in case:
        return {"pages": {}, "warnings": [], "error": case["expect_error"]}
    base = _base_expected()
    changes = case.get("expect_changes", {})
    pages = {
        address: _changed_page(page, changes.get(address, {})) for address, page in base["pages"].items()
    }
    pages.update(case.get("expect_new_pages", {}))
    return {"pages": pages, "warnings": case.get("expect_warnings", base["warnings"]), "error": None}


def _json_with_changes(source: str, changes: dict[str, object]) -> str:
    tree = json.loads(source)
    for key, value in changes.items():
        *group_names, name = key.split(".")
        group = tree
        for group_name in group_names:
            group = group.setdefault(group_name, {})
        if value is ABSENT:
            del group[name]
        else:
            group[name] = value
    return json.dumps(tree, ensure_ascii=False, indent=2)


def _changed_page(page: str, changes: dict[str, str]) -> str:
    for old, new in changes.items():
        if old not in page:
            raise AssertionError(
                f"the case expects a change of {old!r}, which the base page does not contain"
            )
        page = page.replace(old, new)
    return page


def _page_mismatches(actual: dict[str, str], expected: dict[str, str]) -> list[str]:
    addresses = sorted(actual.keys() | expected.keys())
    return [
        _page_difference(address, actual, expected)
        for address in addresses
        if actual.get(address) != expected.get(address)
    ]


def _page_difference(address: str, actual: dict[str, str], expected: dict[str, str]) -> str:
    if address not in actual:
        return f"page {address}: expected, not built"
    if address not in expected:
        return f"page {address}: built, not expected"
    lines = difflib.unified_diff(
        expected[address].splitlines(), actual[address].splitlines(), "expected", "built", lineterm=""
    )
    return f"page {address} differs:\n" + "\n".join(lines)


def _warning_mismatches(actual: list[str], expected: list[str]) -> list[str]:
    return [] if actual == expected else [f"warnings: expected {expected}, got {actual}"]


def _error_mismatches(actual: str | None, expected: list[str] | None) -> list[str]:
    if expected is None:
        return [] if actual is None else [f"unexpected refusal: {actual}"]
    if actual is None:
        return [f"expected a refusal naming {expected}, the build passed"]
    return [f"the refusal does not say {part!r}:\n{actual}" for part in expected if part not in actual]
