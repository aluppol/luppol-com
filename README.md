# luppol.com

[![ci](https://github.com/aluppol/luppol-com/actions/workflows/ci.yml/badge.svg)](https://github.com/aluppol/luppol-com/actions/workflows/ci.yml)

The source of [luppol.com](https://luppol.com), the family hub: one page with a card for each person that links to that person's own site. English is served at the root, Russian under [`/ru/`](https://luppol.com/ru/).

## How it works

```mermaid
flowchart LR
    texts["i18n/en.json, i18n/ru.json<br/>every visible text"] --> generator
    template["src/index.html<br/>the page layout"] --> generator
    generator["build.py and sitegen/<br/>the generator of aluppol/aluppol.github.io"] --> pages["index.html, ru/index.html<br/>generated pages, committed"]
    pages --> github["GitHub Pages<br/>luppol.com"]
    styles["styles.css<br/>shared with albert.luppol.com"] --> github
    source["aluppol/aluppol.github.io<br/>where the generator changes"] -. "copied; CI fails on any difference" .-> generator
```

Every visible text lives in `i18n/<lang>.json`; the template `src/index.html` holds the layout and `{{key}}` placeholders. `python3 build.py` turns them into static pages (`index.html`, `ru/index.html`, and `404.html`, `ru/404.html`, which GitHub Pages shows for a missing address), `sitemap.xml` and `robots.txt`, which are committed, because GitHub Pages serves the repository as it is. Hand-written beside them: `styles.css`, `favicon.svg`, and `og.png`, the link-preview picture, rendered once in a headless browser at 1200×630 from `preview/og.html` (not published).

## One generator for two sites

The generator, its tests and tools, `styles.css`, `_config.yml` and `.gitignore` are the same files, byte for byte, as in [aluppol/aluppol.github.io](https://github.com/aluppol/aluppol.github.io), where they change first; this repository holds a copy. The list of shared paths is in `tools/shared_files.py`. The CI workflow checks out that repository's `main` and runs `python3 tools/shared_files.py <its checkout>`: if any shared file differs, the run fails until the copy here is brought level. The generator itself is described in that repository's README.

## Change a text

1. Edit the value in `i18n/en.json` and `i18n/ru.json`; the keys stay the same in both files.
2. Run `python3 build.py` in the repository root.
3. Commit the JSON files together with the pages the build rewrote.

How to write bold text, links and line breaks inside a text: [`i18n/README.md`](i18n/README.md).

## Build, check, test

```bash
python3 build.py                                    # write the pages, sitemap.xml and robots.txt from src/ and i18n/
python3 build.py --check                            # exit 1 if a committed page is not what the sources produce
python3 -m unittest discover -s tests               # the generator's tests
python3 tools/shared_files.py <checkout of aluppol/aluppol.github.io>   # exit 1 if a shared file differs
```

Both commands of `build.py` exit with 0 when they succeed; with 1 when the build refuses the sources (the message names the file, and the key where the refusal is about one; nothing is written) or when `--check` finds a file that differs from the build, a file that is missing, or a page under `ru/` that no source produces; with 2 on an unknown argument.

The CI workflow runs the tests and `python3 build.py --check` on every push and pull request, with Python 3.11 and the newest Python 3, and compares the shared files with the generator's repository.

## Rules of the site

- No JavaScript and no third-party requests: a page load is the HTML, `/styles.css` and `/favicon.svg`.
- System fonts; light and dark follow `prefers-color-scheme`.
- English and Russian, with the same facts in both.
