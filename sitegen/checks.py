from collections.abc import Iterator, Mapping, Sequence

from sitegen.markup import key_names, link_addresses, variable_names
from sitegen.model import BuildError, LanguageFile, Template
from sitegen.settings import PAGE_VARIABLES, SWITCHER_KEYS
from sitegen.texts import expand_text

LanguageFiles = Mapping[str, LanguageFile]


def source_errors(language_files: LanguageFiles, templates: Sequence[Template]) -> list[str]:
    errors = [
        *_keys_missing_in_some_files(language_files),
        *_unknown_variables(templates),
        *_keys_missing_in_every_file(language_files, templates),
        *_reference_errors(language_files),
        *_link_mismatches(language_files),
    ]
    return list(dict.fromkeys(errors))


def unused_key_warnings(language_files: LanguageFiles, templates: Sequence[Template]) -> list[str]:
    used = {*SWITCHER_KEYS, *_template_keys(templates), *_referenced_keys(language_files)}
    return [f"key '{key}' is not used by any page" for key in sorted(_every_key(language_files) - used)]


def _keys_missing_in_some_files(language_files: LanguageFiles) -> Iterator[str]:
    every_key = _every_key(language_files)
    for language_file in language_files.values():
        for key in sorted(every_key - language_file.texts.keys()):
            yield f"{language_file.path}: missing key '{key}' (present in {_files_with(language_files, key)})"


def _unknown_variables(templates: Sequence[Template]) -> Iterator[str]:
    for template in templates:
        for name in variable_names(template.text):
            if name not in PAGE_VARIABLES:
                yield f"{template.path}: unknown variable {name}"


def _keys_missing_in_every_file(
    language_files: LanguageFiles, templates: Sequence[Template]
) -> Iterator[str]:
    every_key = _every_key(language_files)
    for template in templates:
        for key in sorted(set(key_names(template.text)) - every_key):
            yield f"{template.path}: '{key}' is missing in every language file"
    for key in sorted(set(SWITCHER_KEYS) - every_key):
        yield f"{_all_file_paths(language_files)}: missing key '{key}', which the language switcher needs"


def _reference_errors(language_files: LanguageFiles) -> Iterator[str]:
    for key in sorted(_every_key(language_files)):
        for language_file in language_files.values():
            if key in language_file.texts:
                yield from _expansion_errors(language_file, key)


def _expansion_errors(language_file: LanguageFile, key: str) -> list[str]:
    try:
        expand_text(language_file, key)
    except BuildError as error:
        return [str(error)]
    return []


def _link_mismatches(language_files: LanguageFiles) -> Iterator[str]:
    reference, *translations = language_files.values()
    for translation in translations:
        for key in sorted(reference.texts.keys() & translation.texts.keys()):
            if link_addresses(translation.texts[key]) != link_addresses(reference.texts[key]):
                yield f"{translation.path}: '{key}' must link to the same addresses as in {reference.path}"


def _template_keys(templates: Sequence[Template]) -> set[str]:
    return {key for template in templates for key in key_names(template.text)}


def _referenced_keys(language_files: LanguageFiles) -> set[str]:
    return {
        key
        for language_file in language_files.values()
        for text in language_file.texts.values()
        for key in key_names(text)
    }


def _every_key(language_files: LanguageFiles) -> set[str]:
    return set().union(*(language_file.texts.keys() for language_file in language_files.values()))


def _files_with(language_files: LanguageFiles, key: str) -> str:
    return ", ".join(
        language_file.path for language_file in language_files.values() if key in language_file.texts
    )


def _all_file_paths(language_files: LanguageFiles) -> str:
    return ", ".join(language_file.path for language_file in language_files.values())
