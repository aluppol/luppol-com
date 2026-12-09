LANGUAGES = ("en", "ru")
DEFAULT_LANGUAGE = LANGUAGES[0]
PREFIXES = {language: "" if language == DEFAULT_LANGUAGE else f"/{language}" for language in LANGUAGES}
DEMO_QUERIES = {
    language: "" if language == DEFAULT_LANGUAGE else f"?lang={language}" for language in LANGUAGES
}

TEXT_VARIABLES = ("@lang", "@prefix", "@demo")
PAGE_VARIABLES = (*TEXT_VARIABLES, "@url", "@origin", "@alternates", "@switcher")

LANGUAGE_NAME_KEY = "language.name"
SWITCHER_LABEL_KEY = "language.switcher"
SWITCHER_KEYS = (LANGUAGE_NAME_KEY, SWITCHER_LABEL_KEY)

DOMAIN_FILE = "CNAME"
TEMPLATE_FOLDER = "src"
TEXT_FOLDER = "i18n"

HOME_PAGE = "index"
NOT_FOUND_PAGE = "404"
SITEMAP_ADDRESS = "/sitemap.xml"
ROBOTS_ADDRESS = "/robots.txt"
