"""
Copyright (c) Cutleast
"""

import pytest

from core.file_types.plugin.string import PluginString
from core.string.string_status import StringStatus
from core.string.string_utils import StringUtils
from core.string.types import String, StringList

from ..core_test import CoreTest


class TestStringUtils(CoreTest):
    """
    Tests `core.string.string_utils.StringUtils`.
    """

    def test_map_strings(self) -> None:
        """
        Tests `StringUtils.map_strings()`.
        """

        # given
        original_strings: list[PluginString] = [
            PluginString(
                original="Options: Obsidian Weathers",
                form_id="04000D65|Obsidian Weathers.esp",
                type="SPEL FULL",
                editor_id="ObsidianSpell",
            ),
            PluginString(
                original="Default",
                form_id="04000D62|Obsidian Weathers.esp",
                type="MESG ITXT",
                index=0,
                editor_id="ObsidianMessage",
            ),
            PluginString(
                original="Torch",
                form_id="0001D4EC|Skyrim.esm",
                type="LIGH FULL",
                editor_id="Torch01",
            ),
            PluginString(
                original="AnInternalName",
                form_id="00012345|Skyrim.esm",
                type="LIGH FULL",
                editor_id="Torch01",
                status=StringStatus.NoTranslationRequired,
            ),
            PluginString(
                original="An Unchanged String",
                form_id="00098765|Skyrim.esm",
                type="LIGH FULL",
                editor_id="Torch02",
            ),
        ]
        translation_strings: list[PluginString] = [
            PluginString(
                original="Optionen: Obsidian-Wetter",
                form_id="04000D65|Obsidian Weathers.esp",
                type="SPEL FULL",
                editor_id="ObsidianSpell",
            ),
            PluginString(
                original="Standard",
                form_id="04000D62|Obsidian Weathers.esp",
                type="MESG ITXT",
                index=0,
                editor_id="ObsidianMessage",
            ),
            PluginString(
                original="An Unchanged String",
                form_id="00098765|Skyrim.esm",
                type="LIGH FULL",
                editor_id="Torch02",
            ),
        ]

        # when
        merged_strings: list[PluginString] = StringUtils.map_strings(
            original_strings, translation_strings
        )

        # then
        assert merged_strings == [
            PluginString(
                form_id="04000D65|Obsidian Weathers.esp",
                type="SPEL FULL",
                original="Options: Obsidian Weathers",
                string="Optionen: Obsidian-Wetter",
                editor_id="ObsidianSpell",
                status=StringStatus.TranslationComplete,
            ),
            PluginString(
                form_id="04000D62|Obsidian Weathers.esp",
                type="MESG ITXT",
                original="Default",
                string="Standard",
                index=0,
                editor_id="ObsidianMessage",
                status=StringStatus.TranslationComplete,
            ),
            PluginString(
                original="Torch",
                form_id="0001D4EC|Skyrim.esm",
                type="LIGH FULL",
                editor_id="Torch01",
                status=StringStatus.TranslationRequired,
            ),
            PluginString(
                original="AnInternalName",
                string="AnInternalName",
                form_id="00012345|Skyrim.esm",
                type="LIGH FULL",
                editor_id="Torch01",
                status=StringStatus.NoTranslationRequired,
            ),
            PluginString(
                original="An Unchanged String",
                string="An Unchanged String",
                form_id="00098765|Skyrim.esm",
                type="LIGH FULL",
                editor_id="Torch02",
                status=StringStatus.NoTranslationRequired,
            ),
        ]

    @staticmethod
    def provide_update_string_data() -> list[
        tuple[PluginString, StringList, PluginString]
    ]:
        """
        Provides test data for `test_update_string`.

        Returns:
            list[tuple[String, StringList, String]]: Test data.
        """

        test_data: list[tuple[PluginString, StringList, PluginString]] = []

        # test translation by form id
        string1a = PluginString(
            form_id="1",
            type="SPEL FULL",
            original="Original",
        )
        string1b = PluginString(
            form_id="1",
            type="SPEL FULL",
            original="Original",
            string="Translated",
        )
        string1c = PluginString(
            form_id="1",
            type="SPEL FULL",
            original="Original",
            string="Translated",
            status=StringStatus.TranslationComplete,
        )

        # test translation by original string
        string2a = PluginString(
            form_id="2",
            type="SPEL FULL",
            original="Original",
        )
        string2b = PluginString(
            form_id="a different form id",
            type="SPEL FULL",
            original="Original",
            string="Translated",
        )
        string2c = PluginString(
            form_id="2",
            type="SPEL FULL",
            original="Original",
            string="Translated",
            status=StringStatus.TranslationIncomplete,
        )

        # test that unmatched strings aren't altered
        string3a = PluginString(
            form_id="3",
            type="SPEL FULL",
            original="Original",
        )
        string3b = PluginString(
            form_id="a different form id",
            type="SPEL FULL",
            original="and a different original",
            string="Translated",
        )

        # test that strings not requiring a translation aren't altered by form id
        string4a = PluginString(
            form_id="4",
            type="INFO NAM1",
            original="...",
            string="...",
            status=StringStatus.NoTranslationRequired,
        )
        string4b = PluginString(
            form_id="4",
            type="INFO NAM1",
            original="...",
            string="…",
            status=StringStatus.TranslationComplete,
        )

        # test that strings not requiring a translation aren't altered by original
        string5a = PluginString(
            form_id="5",
            type="INFO NAM1",
            original="...",
            string="...",
            status=StringStatus.NoTranslationRequired,
        )
        string5b = PluginString(
            form_id="a different form id",
            type="INFO NAM1",
            original="...",
            string="…",
            status=StringStatus.TranslationComplete,
        )

        test_data.append((string1a, [string1b], string1c))
        test_data.append((string2a, [string2b], string2c))
        test_data.append((string3a, [string3b], string3a))
        test_data.append((string4a, [string4b], string4a))
        test_data.append((string5a, [string5b], string5a))

        return test_data

    @pytest.mark.parametrize(
        "string_to_update, existing_strings, expected_string",
        provide_update_string_data(),
    )
    def test_match_string(
        self,
        string_to_update: String,
        existing_strings: StringList,
        expected_string: String,
    ) -> None:
        """
        Tests `StringUtils.match_string()`.

        Args:
            string_to_update (String): String to update.
            existing_strings (StringList): Existing strings to use for translation.
            expected_string (String): Expected updated string.
        """

        # given
        input_hash: int = CoreTest.calc_unique_string_hash(string_to_update)
        expected_hash: int = CoreTest.calc_unique_string_hash(expected_string)
        existing_strings_by_id: dict[str, String] = {
            string.id: string for string in existing_strings
        }
        existing_strings_by_original: dict[str, String] = {
            string.original: string for string in existing_strings
        }

        # when
        updated: bool = StringUtils.match_string(
            string_to_update, existing_strings_by_id, existing_strings_by_original
        )
        actual_hash: int = CoreTest.calc_unique_string_hash(string_to_update)

        # then
        assert updated == (input_hash != expected_hash)
        assert actual_hash == expected_hash, (
            f"<{string_to_update}> and <{expected_string}> differ!"
        )

    def test_match_strings_ignores_untranslated_database_strings(self) -> None:
        """
        Tests that `StringUtils.match_strings()` does not use database strings without
        a translation (see issue #224).
        """

        # given
        string_to_update = PluginString(
            form_id="00000D01|Test.esp",
            type="WEAP FULL",
            original="Iron Sword",
            string="Iron Sword",
            status=StringStatus.TranslationRequired,
        )
        database_strings: StringList = [
            PluginString(
                form_id="00000D01|Test.esp",
                type="WEAP FULL",
                original="Iron Sword",
                status=StringStatus.TranslationRequired,
            ),
        ]

        # when
        StringUtils.match_strings([string_to_update], database_strings)

        # then
        assert string_to_update.string == "Iron Sword"
        assert string_to_update.status == StringStatus.TranslationRequired

    def test_update_string_list_keeps_no_translation_required_status(self) -> None:
        """
        Tests that `StringUtils.update_string_list()` keeps the status of added strings
        that don't require a translation, even if a translation for their original text
        is available.
        """

        # given
        translation_strings: StringList = [
            PluginString(
                form_id="00000D01|Test.esp",
                type="INFO NAM1",
                original="...",
                string="…",
                status=StringStatus.TranslationComplete,
            ),
        ]
        original_strings: StringList = [
            PluginString(
                form_id="00000D01|Test.esp",
                type="INFO NAM1",
                original="...",
                status=StringStatus.NoTranslationRequired,
            ),
            PluginString(
                form_id="00000D02|Test.esp",
                type="INFO NAM1",
                original="...",
                status=StringStatus.NoTranslationRequired,
            ),
        ]

        # when
        changed: bool = StringUtils.update_string_list(
            translation_strings=translation_strings, original_strings=original_strings
        )

        # then
        assert changed
        assert len(translation_strings) == 2
        added_string: String = translation_strings[1]
        assert added_string.id == original_strings[1].id
        assert added_string.string == "..."
        assert added_string.status == StringStatus.NoTranslationRequired

    def test_update_string_list_changed_original(self) -> None:
        """
        Tests that `StringUtils.update_string_list()` resets strings with a changed
        original text and only marks them as "translation required" if the new
        original text requires a translation.
        """

        # given
        translation_strings: StringList = [
            PluginString(
                form_id="00000D01|Test.esp",
                type="INFO NAM1",
                original="Hello",
                string="Hallo",
                status=StringStatus.TranslationComplete,
            ),
            PluginString(
                form_id="00000D02|Test.esp",
                type="INFO NAM1",
                original="Hello",
                string="Hallo",
                status=StringStatus.TranslationComplete,
            ),
        ]
        original_strings: StringList = [
            PluginString(
                form_id="00000D01|Test.esp",
                type="INFO NAM1",
                original="...",
                status=StringStatus.NoTranslationRequired,
            ),
            PluginString(
                form_id="00000D02|Test.esp",
                type="INFO NAM1",
                original="Goodbye",
                status=StringStatus.TranslationRequired,
            ),
        ]

        # when
        changed: bool = StringUtils.update_string_list(
            translation_strings=translation_strings, original_strings=original_strings
        )

        # then
        assert changed
        assert translation_strings[0].original == "..."
        assert translation_strings[0].string == "..."
        assert translation_strings[0].status == StringStatus.NoTranslationRequired
        assert translation_strings[1].original == "Goodbye"
        assert translation_strings[1].string == "Goodbye"
        assert translation_strings[1].status == StringStatus.TranslationRequired
