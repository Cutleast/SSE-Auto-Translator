"""
Copyright (c) Cutleast
"""

import random
import re
from pathlib import Path
from typing import Optional
from unittest.mock import MagicMock

import pytest

from core.config.translator_config import TranslatorConfig
from core.database.database import TranslationDatabase
from core.database.translation import Translation
from core.file_types.plugin.string import PluginString
from core.string.string_status import StringStatus
from core.string.types import StringList
from core.translation_context.glossary import TranslationGlossary
from core.utilities.text import find_term, get_words, normalize_word, plain_text


class TestTranslationGlossary:
    """
    Tests `core.translation_context.glossary.TranslationGlossary`.
    """

    VOCABULARY: list[str] = [
        "the",
        "of",
        "dragon",
        "dragons",
        "dragon's",
        "sword",
        "swords",
        "box",
        "boxes",
        "sphere",
        "spheres",
        "dark",
        "brotherhood",
        "s",
        "es",
        "e",
        "elder",
        "scroll",
        "scrolls",
        "whiterun",
        "hold",
        "guard",
    ]
    """Words used for generating terms and texts with many overlaps."""

    @staticmethod
    def __create_glossary(
        user_glossary: dict[str, str], database_strings: Optional[StringList] = None
    ) -> TranslationGlossary:
        """
        Creates a glossary with the specified user glossary and a database with a single
        translation containing the specified strings.

        Args:
            user_glossary (dict[str, str]): The user-configured glossary.
            database_strings (Optional[StringList], optional):
                The strings of the database translation. Defaults to None.

        Returns:
            TranslationGlossary: The created glossary.
        """

        database = MagicMock(spec=TranslationDatabase)
        database.vanilla_translation.strings = {}
        database.user_translations = []
        if database_strings is not None:
            translation = MagicMock(spec=Translation)
            translation.strings = {Path("Test.esp"): database_strings}
            database.user_translations = [translation]

        config = MagicMock(spec=TranslatorConfig)
        config.glossary = user_glossary

        return TranslationGlossary(config, database)

    @staticmethod
    def __scan_brute_force(
        glossary: list[TranslationGlossary.Term], text: str
    ) -> list[str]:
        """
        Scans a text for glossary terms by checking every term of the glossary. This is
        the reference behavior that the indexed lookup must reproduce.

        Args:
            glossary (list[TranslationGlossary.Term]): The sorted glossary.
            text (str): The text to scan.

        Returns:
            list[str]: The originals of the found terms in the order they were found.
        """

        search_text: str = plain_text(text.lower())
        text_keys: frozenset[str] = frozenset(
            normalize_word(word) for word in get_words(search_text)
        )

        found_terms: list[str] = []
        for term in glossary:
            if not term.keys.issubset(text_keys):
                continue

            match: Optional[re.Match[str]] = find_term(
                search_text, term.original, inflected=False
            )
            if match is not None:
                found_terms.append(term.original)
                search_text = (
                    search_text[: match.start()]
                    + " " * len(match.group())
                    + search_text[match.end() :]
                )
                text_keys = frozenset(
                    normalize_word(word) for word in get_words(search_text)
                )

        return found_terms

    def test_longer_terms_take_precedence_over_overlapping_shorter_terms(self) -> None:
        """
        Tests that a shorter term is not found within an already found longer term, but
        still elsewhere in the text.
        """

        # given
        glossary: TranslationGlossary = TestTranslationGlossary.__create_glossary(
            {
                "Dark Brotherhood": "Dunkle Bruderschaft",
                "Brotherhood": "Bruderschaft",
                "Dragon": "Drache",
                "Elder Scroll": "Schriftrolle der Alten",
            }
        )
        text: str = "The <Alias=Player> joined the Dark Brotherhood to fight dragons."
        translation_strings: dict[Path, StringList] = {}

        # when
        terms: list[TranslationGlossary.Term] = glossary.get_terms_of_string(
            text, translation_strings
        )

        # then
        assert [term.original for term in terms] == ["Dark Brotherhood", "Dragon"]

    def test_indexed_lookup_matches_brute_force_scan(self) -> None:
        """
        Tests that the indexed lookup finds exactly the same terms in the same order as
        checking every term of the glossary.
        """

        # given
        rng = random.Random(42)
        user_glossary: dict[str, str] = {}
        for _ in range(300):
            word_count: int = rng.randint(1, 3)
            original: str = " ".join(
                rng.choice(TestTranslationGlossary.VOCABULARY).capitalize()
                for _ in range(word_count)
            )
            user_glossary[original] = original.upper()

        texts: list[str] = []
        for _ in range(300):
            word_count = rng.randint(1, 12)
            texts.append(
                " ".join(
                    rng.choice(TestTranslationGlossary.VOCABULARY)
                    for _ in range(word_count)
                )
            )
        texts.append("The [Dragon] of <mag> Whiterun Hold, 3 swords & 2 boxes.")

        glossary: TranslationGlossary = TestTranslationGlossary.__create_glossary(
            user_glossary
        )
        translation_strings: dict[Path, StringList] = {}
        sorted_glossary: list[TranslationGlossary.Term] = glossary.get_glossary(
            translation_strings
        )
        expected: list[list[str]] = [
            TestTranslationGlossary.__scan_brute_force(sorted_glossary, text)
            for text in texts
        ]

        # when
        terms: list[list[TranslationGlossary.Term]] = glossary.get_terms_of_strings(
            texts, translation_strings
        )

        # then
        actual: list[list[str]] = [
            [term.original for term in text_terms] for text_terms in terms
        ]
        assert actual == expected
        assert any(expected), "The generated texts should contain glossary terms."

    @staticmethod
    def __create_name(original: str) -> PluginString:
        """
        Creates an untranslated plugin string that is a name.

        Args:
            original (str): The original text of the name.

        Returns:
            PluginString: The created name string.
        """

        return PluginString(
            form_id="05000800|Test.esp",
            type="CELL FULL",
            original=original,
            status=StringStatus.TranslationRequired,
        )

    @pytest.mark.parametrize(
        "original, expected",
        [
            ("Whiterun", True),
            ("Hjo", True),
            ("Ab", False),
            ("Ab!", False),
            ("whiterun", False),
            ("The Elder Scroll Of Dragons", True),
            ("The Elder Scroll Of Two Dragons", False),
            ("123", False),
        ],
    )
    def test_is_term_name(self, original: str, expected: bool) -> None:
        """
        Tests that only names with enough characters, a limited number of words and an
        uppercase letter are suitable for glossary terms.
        """

        # given
        string: PluginString = TestTranslationGlossary.__create_name(original)

        # when
        result: bool = TranslationGlossary.is_term_name(string)

        # then
        assert result is expected

    def test_is_term_name_rejects_non_names(self) -> None:
        """
        Tests that strings which are no names are not suitable for glossary terms.
        """

        # given
        string = PluginString(
            form_id="05000801|Test.esp",
            type="INFO NAM1",
            original="Whiterun",
            status=StringStatus.TranslationRequired,
        )

        # when
        result: bool = TranslationGlossary.is_term_name(string)

        # then
        assert not result

    def test_has_term(self) -> None:
        """
        Tests that terms from the database and the user glossary are found ignoring
        case, but names that are unfinished in the database are not.
        """

        # given
        completed_name: PluginString = TestTranslationGlossary.__create_name("Whiterun")
        completed_name.string = "Weißlauf"
        completed_name.status = StringStatus.TranslationComplete
        unfinished_name: PluginString = TestTranslationGlossary.__create_name("Riften")
        glossary: TranslationGlossary = TestTranslationGlossary.__create_glossary(
            {"Dark Brotherhood": "Dunkle Bruderschaft"},
            [completed_name, unfinished_name],
        )

        # then
        assert glossary.has_term("Whiterun")
        assert glossary.has_term("WHITERUN")
        assert glossary.has_term("dark brotherhood")
        assert not glossary.has_term("Riften")
        assert not glossary.has_term("Solitude")

    def test_inconsistent_database_names_are_ignored(self) -> None:
        """
        Tests that names in the database with a "complete" status but without a
        translation are ignored instead of raising an error (see issue #224).
        """

        # given
        inconsistent_name: PluginString = TestTranslationGlossary.__create_name(
            "Whiterun"
        )
        inconsistent_name.status = StringStatus.TranslationComplete

        # when
        glossary: TranslationGlossary = TestTranslationGlossary.__create_glossary(
            {}, [inconsistent_name]
        )

        # then
        assert not glossary.has_term("Whiterun")
