"""
Copyright (c) Cutleast
"""

import re
import unicodedata
from collections import Counter
from functools import cache
from typing import Optional

import snowballstemmer

WORD_PATTERN: re.Pattern[str] = re.compile(r"[^\W\d_]+")
"""Pattern for the natural-language words of a text."""

MARKUP_PATTERN: re.Pattern[str] = re.compile(r"<[^>]*>|\[[^\]]*\]|\{[^}]*\}")
"""Pattern for markup and placeholders that are not considered natural-language text."""

NON_TEXT_PATTERN: re.Pattern[str] = re.compile(r"[^\w\s'’-]|[\d_]")
"""Pattern for numbers and special characters that are not part of words."""

PLACEHOLDER_PATTERN: re.Pattern[str] = re.compile(
    # Markup with attributes and text replacement tags like <font face='...'>,
    # <Alias=Player>, <Alias.ShortName=Player> or <Global=X>.
    r"<[^<>\n]*=[^<>\n]*>"
    # Markup like <p>, <br/>, </font> or <font face'...'> with malformed attributes.
    r"|</?(?:a|b|br|div|font|hr|i|img|li|p|span|textformat|u|ul)(?:\s[^<>\n]*)?/?>"
    # Text replacement tags without a value like <mag>, <BaseName> or <Alias.PronounObj>.
    r"|<(?:area|basename|bribecost|crimegold|dur|mag|pagebreak)>"
    r"|<\w+\.\w+>"
    # Numeric values in descriptions like <25> or <50%>.
    r"|<[+-]?\d+(?:\.\d+)?%?>"
    r"|\[pagebreak\]"
    # Format specifiers in interface strings like {0} or {}.
    r"|\{\d*\}"
    r"|%\d*(?:\.\d+)?[sdif]",
    re.IGNORECASE,
)
"""
Pattern matching a single placeholder. Other text in angle brackets is displayed in-game,
like stage directions in subtitles ("<Laughter>") or "<Missing Name>", and is therefore
not considered a placeholder.
"""

FILE_PATH_PATTERN: re.Pattern[str] = re.compile(
    # Relative or absolute file paths like "meshes\armor\iron.nif" or "C:/Games/a.esp".
    r"\S*[\\/]\S*\.[^\W_]{1,5}"
    # URLs like "https://www.nexusmods.com".
    r"|[a-z][a-z\d+.-]*://\S+",
    re.IGNORECASE,
)
"""Pattern matching a whole text that is a file path or URL without whitespace."""

CHAR_WHITELIST: list[str] = [
    "\n",
    "\r",
    "\t",
    "\u200b",
    "\xa0",
    "\u3000",
]
"""Characters accepted in otherwise non-printable strings."""

STRING_WHITELIST: list[str] = [
    "WoollyRhino",
    "CuSith",
]
"""Known displayed strings that resemble internal identifiers."""

SENTENCE_END_CHARACTERS: str = ".!?:…"
"""Characters ending a sentence, so that the following word starts a new one."""

LINE_BREAK_CHARACTERS: str = "\r\n"
"""Characters ending a line, so that the following word starts a new one."""

OPENING_CHARACTERS: str = "\"'“”„‘’‚«»([{-–—*•"
"""Characters that may precede the first word of a sentence, like quotes or bullets."""

type Occurrences = dict[str, int]
"""A dictionary of terms and occurence count."""


def plain_text(text: str) -> str:
    """
    Cleans a text of all markup and placeholders.

    Args:
        text (str): The text to clean.

    Returns:
        str: The plain text.
    """

    return MARKUP_PATTERN.sub(" ", text)


def remove_non_text(text: str) -> str:
    """
    Removes all markup, numbers and special characters from a text, except for
    apostrophes and hyphens within words, and collapses the remaining whitespace.

    Args:
        text (str): The text to clean.

    Returns:
        str: The text consisting only of words.
    """

    return " ".join(NON_TEXT_PATTERN.sub(" ", plain_text(text)).split()).strip(" '’-")


def normalize_word(word: str) -> str:
    """
    Normalizes a word, so that English plurals like "Spheres" or "Boxes" are the same as
    their singular.

    Args:
        word (str): The word to normalize.

    Returns:
        str: The normalized word.
    """

    return word.lower().rstrip("s").removesuffix("e")


def get_words(text: str) -> list[str]:
    """
    Args:
        text (str): The text to split.

    Returns:
        list[str]: A list of all natural-language words from the text.
    """

    return WORD_PATTERN.findall(text)


@cache
def _compile_term(
    term: str, inflected: bool, word_boundaries: bool
) -> Optional[re.Pattern[str]]:
    """
    Compiles the search pattern for a term. The patterns are cached, as the glossary
    searches far more distinct terms than the internal cache of `re` can hold.

    Args:
        term (str): The term to compile the pattern for.
        inflected (bool): Whether to consider inflection suffixes.
        word_boundaries (bool):
            Whether the words of the term must start at word boundaries. If False, the
            term is searched anywhere in the text, ignoring inflection suffixes.

    Returns:
        Optional[re.Pattern[str]]: The pattern or None if the term contains no words.
    """

    words: list[str] = get_words(term)
    if not words:
        return None

    if not word_boundaries:
        return re.compile(r"\W*".join(re.escape(word) for word in words), re.IGNORECASE)

    suffix: str = r"\w*" if inflected else r"(?:e?s|'s)?\b"
    pattern: str = (
        r"\b" + (suffix + r"\W+").join(re.escape(word) for word in words) + suffix
    )

    return re.compile(pattern, re.IGNORECASE)


def find_term(
    text: str,
    term: str,
    start: int = 0,
    inflected: bool = True,
    word_boundaries: bool = True,
) -> Optional[re.Match[str]]:
    """
    Searches a term in a text, ignoring case, markup and inflection suffixes. Each word
    of the term must start at a word boundary and may be followed by a suffix, so that
    "Dark Brotherhood" matches "Dunklen Bruderschaft" for the term "Dunkle Bruderschaft"
    and "Weißlauf" matches "Weißlaufs".

    Args:
        text (str): The text to search.
        term (str): The term to search for.
        start (int, optional): The position to start searching from. Defaults to 0.
        inflected (bool, optional):
            Whether to consider inflection suffixes. Defaults to True.
        word_boundaries (bool, optional):
            Whether the words of the term must start at word boundaries. Must be False
            for languages without spaces between words, like Chinese and Japanese.
            Defaults to True.

    Returns:
        Optional[re.Match[str]]: The first match or None if the term is not found.
    """

    pattern: Optional[re.Pattern[str]] = _compile_term(term, inflected, word_boundaries)
    if pattern is None:
        return None

    return pattern.search(plain_text(text), start)


def find_all_terms(
    text: str, term: str, inflected: bool = True, word_boundaries: bool = True
) -> list[re.Match[str]]:
    """
    Searches a term in a text, ignoring case, markup and inflection suffixes.
    Similar to `find_term`, but returns a list of all matches, instead of just the first
    one.

    Args:
        text (str): The text to search.
        term (str): The term to search for.
        inflected (bool, optional):
            Whether to consider inflection suffixes. Defaults to True.
        word_boundaries (bool, optional):
            Whether the words of the term must start at word boundaries.
            Defaults to True.

    Returns:
        list[re.Match[str]]: The matches or an empty list if the term is not found.
    """

    pattern: Optional[re.Pattern[str]] = _compile_term(term, inflected, word_boundaries)
    if pattern is None:
        return []

    return list(pattern.finditer(plain_text(text)))


def fold_word(word: str) -> str:
    """
    Folds a word for a case- and accent-insensitive comparison, so that "Stäbe" becomes
    "stabe" and "Weißlauf" becomes "weisslauf". Diacritics are only removed from Latin
    letters, since marks in other scripts (e.g. "й" or "が") form distinct letters.

    Args:
        word (str): The word to fold.

    Returns:
        str: The folded word.
    """

    decomposed: str = unicodedata.normalize("NFD", word.casefold())

    folded_chars: list[str] = []
    is_latin_base: bool = False
    for char in decomposed:
        if not unicodedata.combining(char):
            is_latin_base = unicodedata.name(char, "").startswith("LATIN ")
            folded_chars.append(char)
        elif not is_latin_base:
            folded_chars.append(char)

    # Recompose to restore non-Latin letters with their marks and to keep Hangul (Korean)
    # syllables intact, which are decomposed into their jamo (Unicode block)
    return unicodedata.normalize("NFC", "".join(folded_chars))


@cache
def stem_word(word: str, algorithm: Optional[str]) -> str:
    """
    Reduces a word to its folded stem, so that "Daedrafürsten" and "Daedrafürst" share
    the same stem. The stems are cached, as the same words are stemmed repeatedly.

    Args:
        word (str): The word to stem.
        algorithm (Optional[str]):
            The name of the Snowball stemmer algorithm or None to only fold the word.

    Returns:
        str: The folded stem of the word.
    """

    if algorithm is None:
        return fold_word(word)

    # A new stemmer per word, as the stemmers are stateful and not thread-safe
    stemmer = snowballstemmer.stemmer(algorithm)

    return fold_word(stemmer.stemWord(word.lower()))


def get_word_stems(
    word: str, algorithm: Optional[str], loose_suffixes: tuple[str, ...]
) -> list[str]:
    """
    Reduces a word to its folded stem and to the folded stems of the word without each
    of the loose suffixes it ends with, so that "Vaerminas" also yields the stem of
    "Vaermina", although the German stemmer keeps the "s" after vowels.

    Args:
        word (str): The word to stem.
        algorithm (Optional[str]):
            The name of the Snowball stemmer algorithm or None to only fold the word.
        loose_suffixes (tuple[str, ...]):
            The suffixes that the stemmer does not remove from every word.

    Returns:
        list[str]: The stem of the word, followed by the stems without loose suffixes.
    """

    stems: list[str] = [stem_word(word, algorithm)]
    lowered_word: str = word.lower()

    for suffix in loose_suffixes:
        base_word: str = lowered_word.removesuffix(suffix)

        if base_word and base_word != lowered_word:
            stems.append(stem_word(base_word, algorithm))

    return stems


def find_term_stems(
    text: str, term: str, algorithm: Optional[str], min_stem_length: int
) -> bool:
    """
    Checks loosely if a term occurs in a text, by searching the stem of each word of the
    term in the stems of the words of the text. This also finds terms that were
    inflected with a changed stem, like "Stab" in "Stäbe", or that became part of
    compounds, like "Seelenstein" in "Riesenseelensteinen", but may find unrelated words
    as well, like "Mann" in "Kaufmann".

    Args:
        text (str): The text to search.
        term (str): The term to search for.
        algorithm (Optional[str]):
            The name of the Snowball stemmer algorithm or None to only fold the words.
        min_stem_length (int):
            The minimum length of a stem to be searched within words. Shorter stems
            must be at the start of a word.

    Returns:
        bool: True if the stems of all words of the term occur in the text.
    """

    text_stems: list[str] = [
        stem_word(word, algorithm) for word in get_words(plain_text(text))
    ]

    for term_word in get_words(term):
        term_stem: str = stem_word(term_word, algorithm)

        found: bool
        if len(term_stem) >= min_stem_length:
            found = any(term_stem in text_stem for text_stem in text_stems)
        else:
            found = any(text_stem.startswith(term_stem) for text_stem in text_stems)

        if not found:
            return False

    return True


def is_at_sentence_start(text: str, match: re.Match[str]) -> bool:
    """
    Checks if a match is at the start of a sentence. This is the case if it is only
    preceded by whitespace and opening characters, like quotes, brackets or bullets,
    which follow the start of the text, a line break or a sentence-ending punctuation.

    Args:
        text (str): The text that was searched for the match.
        match (re.Match[str]): The match to check.

    Returns:
        bool: True if the match is at the start of a sentence, False otherwise.
    """

    for character in reversed(text[: match.start()]):
        if character in LINE_BREAK_CHARACTERS:
            return True

        if character.isspace() or character in OPENING_CHARACTERS:
            continue

        return character in SENTENCE_END_CHARACTERS

    return True


def get_placeholders(text: str) -> Occurrences:
    """
    Counts the occurrences of each placeholder in a text.

    Args:
        text (str): Text to search.

    Returns:
        Occurrences: Number of occurrences per placeholder.
    """

    return dict(Counter(PLACEHOLDER_PATTERN.findall(text)))


def remove_placeholders(text: str) -> str:
    """
    Removes all placeholders and markup tags from a text and strips the result. In
    contrast to `plain_text`, text in square and curly brackets is kept, unless it is a
    known placeholder, as it may be displayed to users, like "[Locked]".

    Args:
        text (str): The text to clean.

    Returns:
        str: The text without placeholders.
    """

    return PLACEHOLDER_PATTERN.sub(" ", text).strip()


def has_words(text: str) -> bool:
    """
    Checks whether a text contains at least one natural-language word.

    Args:
        text (str): The text to check.

    Returns:
        bool: Whether the text contains a word.
    """

    return WORD_PATTERN.search(text) is not None


def is_printable(text: str) -> bool:
    """
    Checks whether a text consists only of printable or whitelisted characters, like
    line breaks or non-breaking spaces.

    Args:
        text (str): The text to check.

    Returns:
        bool: Whether all characters of the text are printable.
    """

    # Fully printable texts are accepted without checking each character in Python.
    return text.isprintable() or all(
        char.isprintable() or char in CHAR_WHITELIST for char in text
    )


def is_camel_case(text: str) -> bool:
    """
    Checks whether a text is camelCase or PascalCase without spaces.

    Args:
        text (str): Text to check.

    Returns:
        bool: Whether the text resembles camelCase or PascalCase.
    """

    if len(text) < 3:
        return False

    # The C-level checks run first so that most texts never reach the generator.
    return (
        text.isalnum()
        and not text.isupper()
        and any(char.isupper() and char.isalpha() for char in text[2:])
    )


def is_snake_case(text: str) -> bool:
    """
    Checks whether a text is snake_case without spaces.

    Args:
        text (str): Text to check.

    Returns:
        bool: Whether the text resembles snake_case.
    """

    return not any(char.isspace() for char in text) and "_" in text


def is_file_path(text: str) -> bool:
    """
    Checks whether a text is a file path or URL without whitespace.

    Args:
        text (str): Text to check.

    Returns:
        bool: Whether the text resembles a file path or URL.
    """

    return FILE_PATH_PATTERN.fullmatch(text) is not None


def requires_translation(text: str) -> bool:
    """
    Checks whether a text likely contains plain text that is displayed to users and
    therefore requires translation. Texts that consist only of placeholders, markup,
    numbers and punctuation (like "..." or '<img src="example.png" />') or that resemble
    internal identifiers, file paths or URLs do not require translation.

    Args:
        text (str): Text to check.

    Returns:
        bool: Whether the text is likely to require translation.
    """

    if text in STRING_WHITELIST:
        return True

    if not is_printable(text):
        return False

    # Placeholders like "<Alias=Player>" or HTML tags are not checked, so that their
    # contents are neither mistaken for words nor for identifiers.
    remaining_text: str = remove_placeholders(text)
    if not has_words(remaining_text):
        return False

    return not (
        is_camel_case(remaining_text)
        or is_snake_case(remaining_text)
        or is_file_path(remaining_text)
    )
