"""
Copyright (c) Cutleast
"""

from typing import Optional

import pytest
from cutleast_core_lib.test.utils import Utils
from cutleast_core_lib.ui.widgets.enum_placeholder_dropdown import (
    EnumPlaceholderDropdown,
)
from PySide6.QtWidgets import QCheckBox
from pytestqt.qtbot import QtBot

from core.config.user_config import UserConfig
from core.utilities.game_language import GameLanguage
from tests.base_test import BaseTest
from ui.startup_dialog.setup_page import SetupPage


class TestSetupPage(BaseTest):
    """
    Tests `ui.startup_dialog.setup_page.SetupPage`.
    """

    LANG_DROPDOWN: tuple[str, type[EnumPlaceholderDropdown[GameLanguage]]] = (
        "lang_dropdown",
        EnumPlaceholderDropdown,
    )
    """Identifier for accessing the private lang_dropdown field."""

    USE_NEXUS_BOX: tuple[str, type[QCheckBox]] = "use_nexus_box", QCheckBox
    """Identifier for accessing the private use_nexus_box field."""

    langs: list[tuple[Optional[str], Optional[GameLanguage]]] = [
        ("french", GameLanguage.French),
        ("german", GameLanguage.German),
        (None, None),
    ]

    @pytest.mark.parametrize("lang, expected_output", langs)
    def test_preselected_lang(
        self,
        lang: Optional[str],
        expected_output: Optional[GameLanguage],
        monkeypatch: pytest.MonkeyPatch,
        qtbot: QtBot,
    ) -> None:
        """
        Tests the preselected language for the game based on the system language.
        """

        # given
        monkeypatch.setattr(
            "core.utilities.localisation.LocalisationUtils.detect_preferred_lang",
            lambda: lang,
        )

        # when
        setup_page = SetupPage()
        qtbot.addWidget(setup_page)
        lang_dropdown: EnumPlaceholderDropdown[GameLanguage] = Utils.get_private_field(
            setup_page, *TestSetupPage.LANG_DROPDOWN
        )

        # then
        assert lang_dropdown.getCurrentValue() == expected_output

    @pytest.fixture
    def setup_page(self, monkeypatch: pytest.MonkeyPatch, qtbot: QtBot) -> SetupPage:
        """
        Creates a setup page with German as preselected language.

        Args:
            monkeypatch (pytest.MonkeyPatch): Fixture for patching attributes.
            qtbot (QtBot): Fixture for Qt widgets.

        Returns:
            SetupPage: The setup page.
        """

        monkeypatch.setattr(
            "core.utilities.localisation.LocalisationUtils.detect_preferred_lang",
            lambda: "german",
        )
        setup_page = SetupPage()
        qtbot.addWidget(setup_page)

        return setup_page

    def test_requires_login_when_nexus_mods_enabled(
        self, setup_page: SetupPage, qtbot: QtBot
    ) -> None:
        """
        Tests that the page is invalid without a login when Nexus Mods is enabled.
        """

        # given
        use_nexus_box: QCheckBox = Utils.get_private_field(
            setup_page, *TestSetupPage.USE_NEXUS_BOX
        )
        use_nexus_box.setChecked(False)

        # when
        with qtbot.waitSignal(setup_page.valid_signal) as blocker:
            use_nexus_box.setChecked(True)

        # then
        assert blocker.args == [False]

    def test_valid_without_login_when_nexus_mods_disabled(
        self, setup_page: SetupPage, qtbot: QtBot
    ) -> None:
        """
        Tests that the page is valid without a login when Nexus Mods is disabled.
        """

        # given
        use_nexus_box: QCheckBox = Utils.get_private_field(
            setup_page, *TestSetupPage.USE_NEXUS_BOX
        )

        # when
        with qtbot.waitSignal(setup_page.valid_signal) as blocker:
            use_nexus_box.setChecked(False)

        # then
        assert blocker.args == [True]

    def test_apply_disables_nexus_mods(self, setup_page: SetupPage) -> None:
        """
        Tests that `apply` disables Nexus Mods and clears the credentials.
        """

        # given
        use_nexus_box: QCheckBox = Utils.get_private_field(
            setup_page, *TestSetupPage.USE_NEXUS_BOX
        )
        use_nexus_box.setChecked(False)
        config: UserConfig = UserConfig.create()
        config.api_key = "key"

        # when
        setup_page.apply(config)

        # then
        assert not config.use_nexus_mods
        assert config.api_key is None
        assert config.nexus_website_session is None
