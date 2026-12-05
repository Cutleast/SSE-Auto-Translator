"""
Copyright (c) Cutleast
"""

import re
from typing import Optional

import pytest

from core.utilities.game_language import GameLanguage
from core.utilities.text import (
    Occurrences,
    find_all_terms,
    find_term,
    find_term_stems,
    fold_word,
    get_placeholders,
    get_word_stems,
    get_words,
    is_at_sentence_start,
    is_camel_case,
    is_file_path,
    is_snake_case,
    normalize_word,
    plain_text,
    remove_non_text,
    remove_placeholders,
    requires_translation,
    stem_word,
)


class TestText:
    """
    Tests `core.utilities.text`.
    """

    TEST_FIND_TERM_WITHOUT_WORD_BOUNDARIES_DATA: list[tuple[str, str]] = [
        ("你就是传说中的龙裔。", "龙裔"),
        ("你是龙裔。", "龙裔"),
        ("伝説のドラゴンボーンが来た", "ドラゴンボーン"),
    ]

    @pytest.mark.parametrize("text, term", TEST_FIND_TERM_WITHOUT_WORD_BOUNDARIES_DATA)
    def test_find_term_without_word_boundaries(self, text: str, term: str) -> None:
        """
        Tests that terms are found within the text of languages without spaces between
        words.
        """

        # when
        with_boundaries: bool = find_term(text, term) is not None
        without_boundaries: bool = (
            find_term(text, term, word_boundaries=False) is not None
        )

        # then
        assert not with_boundaries
        assert without_boundaries

    TEST_FOLD_WORD_DATA: list[tuple[str, str]] = [
        ("Stäbe", "stabe"),
        ("Weißlauf", "weisslauf"),
        ("Âme", "ame"),
        ("형제단", "형제단"),
        ("Йорлунд", "йорлунд"),
        ("Ёлка", "ёлка"),
        ("ガルドール", "ガルドール"),
        ("Ἄλφα", "ἄλφα"),
    ]

    @pytest.mark.parametrize("word, expected_output", TEST_FOLD_WORD_DATA)
    def test_fold_word(self, word: str, expected_output: str) -> None:
        """
        Tests that words are folded case- and accent-insensitively.
        """

        # when
        output: str = fold_word(word)

        # then
        assert output == expected_output

    TEST_FIND_TERM_STEMS_DATA: list[tuple[str, str, GameLanguage, bool]] = [
        ("Ein Riesenseelenstein liegt hier.", "Seelenstein", GameLanguage.German, True),
        ("Zwei Zauberstäbe.", "Stab", GameLanguage.German, True),
        ("Die Daedrafürsten zürnen.", "Daedrafürst", GameLanguage.German, True),
        ("Die Männer kommen.", "Mann", GameLanguage.German, True),
        ("Die Jarlsfrau spricht.", "Jarl", GameLanguage.German, True),
        ("Der Stein liegt da.", "Seelenstein", GameLanguage.German, False),
        ("Les pierres d'âmes", "pierre d'âme", GameLanguage.French, True),
        ("Las gemas de almas", "gema de alma", GameLanguage.Spanish, True),
        ("암흑형제단에 가입", "형제단", GameLanguage.Korean, True),
        ("어둠의 길드", "형제단", GameLanguage.Korean, False),
    ]

    @pytest.mark.parametrize(
        "text, term, language, expected_output", TEST_FIND_TERM_STEMS_DATA
    )
    def test_find_term_stems(
        self, text: str, term: str, language: GameLanguage, expected_output: bool
    ) -> None:
        """
        Tests that terms are found loosely within compounds and with changed stems.
        """

        # when
        output: bool = find_term_stems(
            text, term, language.stemmer_algorithm, language.min_stem_length
        )

        # then
        assert output == expected_output

    TEST_GET_WORD_STEMS_DATA: list[tuple[str, str, GameLanguage, bool]] = [
        ("Vaerminas", "Vaermina", GameLanguage.German, True),
        ("Ulfrics", "Ulfric", GameLanguage.German, True),
        ("Sheogoraths", "Sheogorath", GameLanguage.German, True),
        ("Jarls", "Jarl", GameLanguage.Spanish, True),
        ("Ulfrics", "Ulfric", GameLanguage.Portuguese, True),
        ("Daedras", "Daedra", GameLanguage.Italian, True),
        ("Vaerminas", "Vaermina", GameLanguage.French, True),
        ("Vaerminax", "Vaermina", GameLanguage.German, False),
        ("Vaerminas", "Vaermina", GameLanguage.Turkish, False),
    ]

    @pytest.mark.parametrize(
        "word, known_word, language, expected_output", TEST_GET_WORD_STEMS_DATA
    )
    def test_get_word_stems(
        self, word: str, known_word: str, language: GameLanguage, expected_output: bool
    ) -> None:
        """
        Tests that the stems of a word include the stem of a known word, if the word
        only differs from it by an inflection or a loose suffix of the language.
        """

        # given
        known_stem: str = stem_word(known_word, language.stemmer_algorithm)

        # when
        stems: list[str] = get_word_stems(
            word, language.stemmer_algorithm, language.loose_suffixes
        )

        # then
        assert (known_stem in stems) == expected_output

    @pytest.mark.parametrize(
        "text, expected_output",
        [
            ("Deals <mag> damage.", "Deals   damage."),
            ("[pagebreak]Page {0}", " Page  "),
            ("No markup", "No markup"),
        ],
    )
    def test_plain_text(self, text: str, expected_output: str) -> None:
        """
        Tests that markup and placeholders are replaced with whitespace.

        Args:
            text (str): The input text.
            expected_output (str): The expected plain text.
        """

        # when
        actual_output: str = plain_text(text)

        # then
        assert actual_output == expected_output

    @pytest.mark.parametrize(
        "text, expected_output",
        [
            ("Deals <mag> points of damage!", "Deals points of damage"),
            ("'Tis the dragon's hoard, 100 gold.", "Tis the dragon's hoard gold"),
            pytest.param(
                "Face Cover - Full",
                "Face Cover Full",
                marks=pytest.mark.xfail(
                    strict=True,
                    reason="Hyphens that are not within a word are not removed.",
                ),
            ),
            ("Iron-bound chest", "Iron-bound chest"),
        ],
    )
    def test_remove_non_text(self, text: str, expected_output: str) -> None:
        """
        Tests that only words (including inner apostrophes and hyphens) remain.

        Args:
            text (str): The input text.
            expected_output (str): The expected text.
        """

        # when
        actual_output: str = remove_non_text(text)

        # then
        assert actual_output == expected_output

    @pytest.mark.parametrize(
        "word, expected_output",
        [("Spheres", "spher"), ("Sphere", "spher"), ("Boxes", "box"), ("Box", "box")],
    )
    def test_normalize_word(self, word: str, expected_output: str) -> None:
        """
        Tests that singular and plural forms are normalized to the same word.

        Args:
            word (str): The input word.
            expected_output (str): The expected normalized word.
        """

        # when
        actual_output: str = normalize_word(word)

        # then
        assert actual_output == expected_output

    def test_get_words(self) -> None:
        """
        Tests that only natural-language words are returned.
        """

        # when
        words: list[str] = get_words("Weißlauf's 2nd gate_keeper, <Alias=Player>!")

        # then
        assert words == ["Weißlauf", "s", "nd", "gate", "keeper", "Alias", "Player"]

    @pytest.mark.parametrize(
        "text, term, inflected, expected_match",
        [
            (
                "Die Dunklen Bruderschaft",
                "Dunkle Bruderschaft",
                True,
                "Dunklen Bruderschaft",
            ),
            ("Weißlaufs Tore", "Weißlauf", True, "Weißlaufs"),
            ("Weißlaufs Tore", "Weißlauf", False, "Weißlaufs"),
            ("Weißlaufer Tore", "Weißlauf", False, None),
            # markup is ignored, the match refers to the plain text
            (
                "The <b>Jarl</b> of Whiterun",
                "Jarl of Whiterun",
                True,
                "Jarl  of Whiterun",
            ),
            ("The Jarl of Whiterun", "Jarl of Whiterun", True, "Jarl of Whiterun"),
            ("Nothing here", "Whiterun", True, None),
            ("Anything", "123", True, None),
        ],
    )
    def test_find_term(
        self,
        text: str,
        term: str,
        inflected: bool,
        expected_match: Optional[str],
    ) -> None:
        """
        Tests that terms are found case-insensitively with optional inflection
        suffixes.

        Args:
            text (str): The text to search.
            term (str): The term to search for.
            inflected (bool): Whether to consider inflection suffixes.
            expected_match (Optional[str]): The expected matched text.
        """

        # when
        match: Optional[re.Match[str]] = find_term(text, term, inflected=inflected)

        # then
        assert (match.group() if match is not None else None) == expected_match

    def test_find_all_terms(self) -> None:
        """
        Tests that all occurrences of a term are found.
        """

        # when
        matches: list[re.Match[str]] = find_all_terms(
            "Whiterun guards protect Whiterun's gates.", "Whiterun"
        )

        # then
        assert [match.group() for match in matches] == ["Whiterun", "Whiterun"]

    @pytest.mark.parametrize(
        "text, term, expected_output",
        [
            ("Hold the line!", "Hold", True),
            ('He said: "Hold the line!"', "Hold", True),
            ("Rule the Hold.", "Hold", False),
            ("First line\n- Hold on", "Hold", True),
        ],
    )
    def test_is_at_sentence_start(
        self, text: str, term: str, expected_output: bool
    ) -> None:
        """
        Tests the detection of matches at the start of a sentence.

        Args:
            text (str): The searched text.
            term (str): The term to search for.
            expected_output (bool): Whether the match is at a sentence start.
        """

        # given
        match: Optional[re.Match[str]] = find_term(text, term)
        assert match is not None

        # when
        actual_output: bool = is_at_sentence_start(text, match)

        # then
        assert actual_output == expected_output

    def test_get_placeholders(self) -> None:
        """
        Tests that all supported placeholder kinds are counted.
        """

        # when
        placeholders: Occurrences = get_placeholders(
            "<mag> for <dur>s, <mag> again [pagebreak] {0} {} %d %.2f %s "
            "<Alias.ShortName=Player> <BribeCost> <25%> <font color='#FF0000'></font> "
            "<br/> <font face'$HandwrittenFont'> <pagebreak> <Alias.PronounObj> "
            "<Laughter> <breathing hard>"
        )

        # then
        assert placeholders == {
            "<mag>": 2,
            "<dur>": 1,
            "<Alias.ShortName=Player>": 1,
            "<BribeCost>": 1,
            "<25%>": 1,
            "<font color='#FF0000'>": 1,
            "</font>": 1,
            "<br/>": 1,
            "<font face'$HandwrittenFont'>": 1,
            "<pagebreak>": 1,
            "<Alias.PronounObj>": 1,
            "[pagebreak]": 1,
            "{0}": 1,
            "{}": 1,
            "%d": 1,
            "%.2f": 1,
            "%s": 1,
        }

    @pytest.mark.parametrize(
        "text, expected_output",
        [
            ("Iron Sword", True),
            ("Deals <mag> points of damage.", True),
            ("<Alias=Player>'s house", True),
            ("Hello <Alias=Some_Actor>, how are you?", True),
            ("[Locked]", True),
            ("Line one\nLine two", True),
            ("龙裔", True),
            ("WoollyRhino", True),
            ("A", True),
            ("<Laughter>", True),
            ("<NOT BOUND>", True),
            ("<Missing Name>", True),
            ("...", False),
            ('<img src="example.png" />', False),
            ("<p>", False),
            ("<Alias=Player>", False),
            ("<BaseName>", False),
            ("<50%>", False),
            ("</font><br/>", False),
            ("[pagebreak]", False),
            ("{0} %d", False),
            ("100", False),
            ("- 5% -", False),
            ("", False),
            ("   ", False),
            ("Text\x00", False),
            ("IronSwordEditorId", False),
            ("iron_sword", False),
            ("meshes\\armor\\iron.nif", False),
            ("https://www.nexusmods.com", False),
        ],
    )
    def test_requires_translation(self, text: str, expected_output: bool) -> None:
        """
        Tests that only texts with displayed plain text require translation.

        Args:
            text (str): The text to check.
            expected_output (bool): Whether the text is expected to require translation.
        """

        # when
        actual_output: bool = requires_translation(text)

        # then
        assert actual_output == expected_output

    def test_remove_placeholders(self) -> None:
        """
        Tests that placeholders are removed, but bracketed text is kept.
        """

        # when
        actual_output: str = remove_placeholders("<font color='#FF0000'>[Locked]</font>")

        # then
        assert actual_output == "[Locked]"

    @pytest.mark.parametrize(
        "text, expected_output",
        [
            ("IronSword", True),
            ("ironSword", True),
            ("Iron", False),
            ("IRON", False),
            ("Iron Sword", False),
            ("Ab", False),
        ],
    )
    def test_is_camel_case(self, text: str, expected_output: bool) -> None:
        """
        Tests that camelCase and PascalCase identifiers are detected.

        Args:
            text (str): The text to check.
            expected_output (bool): Whether the text is expected to be camelCase.
        """

        # when
        actual_output: bool = is_camel_case(text)

        # then
        assert actual_output == expected_output

    @pytest.mark.parametrize(
        "text, expected_output",
        [("iron_sword", True), ("Iron Sword", False), ("an iron_sword", False)],
    )
    def test_is_snake_case(self, text: str, expected_output: bool) -> None:
        """
        Tests that snake_case identifiers are detected.

        Args:
            text (str): The text to check.
            expected_output (bool): Whether the text is expected to be snake_case.
        """

        # when
        actual_output: bool = is_snake_case(text)

        # then
        assert actual_output == expected_output

    @pytest.mark.parametrize(
        "text, expected_output",
        [
            ("meshes\\armor\\iron.nif", True),
            ("C:/Games/Skyrim/Data/Skyrim.esm", True),
            ("textures/interface/map.dds", True),
            ("http://example.com/page", True),
            ("and/or", False),
            ("Him/Her", False),
            ("file.txt", False),
            ("See meshes/iron.nif", False),
        ],
    )
    def test_is_file_path(self, text: str, expected_output: bool) -> None:
        """
        Tests that file paths and URLs are detected.

        Args:
            text (str): The text to check.
            expected_output (bool): Whether the text is expected to be a file path.
        """

        # when
        actual_output: bool = is_file_path(text)

        # then
        assert actual_output == expected_output
