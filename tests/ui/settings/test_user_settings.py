"""
Copyright (c) Cutleast
"""

from copy import copy
from pathlib import Path

import pytest
from cutleast_core_lib.core.config.exceptions import ConfigValidationError
from cutleast_core_lib.core.config.manager import ConfigManager
from cutleast_core_lib.test.utils import Utils
from cutleast_core_lib.ui.widgets.enum_dropdown import EnumDropdown
from mod_manager_lib.ui.instance_selector.instance_selector_widget import (
    InstanceSelectorWidget,
)
from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton
from pytestqt.qtbot import QtBot

from core.config.user_config import UserConfig
from core.translation_provider.provider_preference import ProviderPreference
from core.utilities.game_language import GameLanguage
from tests.base_test import BaseTest
from tests.setup.data_factory import DataFactory
from ui.settings.user_settings import UserSettings


class TestUserSettings(BaseTest):
    """
    Tests `ui.settings.user_settings.UserSettings`.
    """

    LANG_BOX: tuple[str, type[EnumDropdown[GameLanguage]]] = (
        "lang_box",
        EnumDropdown[GameLanguage],
    )
    SOURCE_LABEL: tuple[str, type[QLabel]] = "source_label", QLabel
    SOURCE_BOX: tuple[str, type[EnumDropdown[ProviderPreference]]] = (
        "source_box",
        EnumDropdown[ProviderPreference],
    )
    USE_NEXUS_BOX: tuple[str, type[QCheckBox]] = "use_nexus_box", QCheckBox
    NEXUS_LOGIN_ROW_LABEL: tuple[str, type[QLabel]] = "nexus_login_row_label", QLabel
    NEXUS_LOGIN_BUTTON: tuple[str, type[QPushButton]] = (
        "nexus_login_button",
        QPushButton,
    )
    MASTERLIST_BOX: tuple[str, type[QCheckBox]] = "masterlist_box", QCheckBox

    MODINSTANCE_SELECTOR: tuple[str, type[InstanceSelectorWidget]] = (
        "modinstance_selector",
        InstanceSelectorWidget,
    )

    @pytest.fixture
    def user_config_manager(self, tmp_path: Path) -> ConfigManager[UserConfig]:
        """
        Creates a manager for a default UserConfig.

        Args:
            tmp_path (Path): The temporary folder of the test.

        Returns:
            ConfigManager[UserConfig]: The config manager.
        """

        return DataFactory.config_manager(DataFactory.user_config(), tmp_path)

    @pytest.fixture
    def user_settings(
        self, user_config_manager: ConfigManager[UserConfig], qtbot: QtBot
    ) -> UserSettings:
        """
        Returns a new `UserSettings` instance for tests.
        """

        user_settings = UserSettings(user_config_manager)
        qtbot.addWidget(user_settings)

        return user_settings

    def test_initial(
        self, user_settings: UserSettings, user_config_manager: ConfigManager[UserConfig]
    ) -> None:
        """
        Tests the initial state of the `UserSettings` instance.
        """

        # given
        user_config: UserConfig = user_config_manager.config

        lang_box: EnumDropdown[GameLanguage] = Utils.get_private_field(
            user_settings, *TestUserSettings.LANG_BOX
        )
        source_label: QLabel = Utils.get_private_field(
            user_settings, *TestUserSettings.SOURCE_LABEL
        )
        source_box: EnumDropdown[ProviderPreference] = Utils.get_private_field(
            user_settings, *TestUserSettings.SOURCE_BOX
        )
        use_nexus_box: QCheckBox = Utils.get_private_field(
            user_settings, *TestUserSettings.USE_NEXUS_BOX
        )
        nexus_login_button: QPushButton = Utils.get_private_field(
            user_settings, *TestUserSettings.NEXUS_LOGIN_BUTTON
        )
        masterlist_box: QCheckBox = Utils.get_private_field(
            user_settings, *TestUserSettings.MASTERLIST_BOX
        )

        # then
        assert lang_box.getCurrentValue() == user_config.language
        assert source_label.isEnabled() == (user_config.language == GameLanguage.French)
        assert source_box.isEnabled() == (user_config.language == GameLanguage.French)
        assert source_box.getCurrentValue() == user_config.provider_preference
        assert use_nexus_box.isChecked() == user_config.use_nexus_mods
        assert nexus_login_button.isEnabled() == user_config.use_nexus_mods
        assert masterlist_box.isChecked() == user_config.use_masterlist

    def test_apply(
        self, user_settings: UserSettings, user_config_manager: ConfigManager[UserConfig]
    ) -> None:
        """
        Tests the `apply` method of the `UserSettings` instance.
        """

        # given
        user_config: UserConfig = user_config_manager.config
        old_config: UserConfig = copy(user_config)

        # when
        user_settings.apply()

        # then
        assert user_config == old_config

    def test_validate_raises_for_missing_nexus_login(
        self, user_settings: UserSettings
    ) -> None:
        """
        Tests that `validate` requires a login when Nexus Mods is enabled.
        """

        # given
        source_box: EnumDropdown[ProviderPreference] = Utils.get_private_field(
            user_settings, *TestUserSettings.SOURCE_BOX
        )
        use_nexus_box: QCheckBox = Utils.get_private_field(
            user_settings, *TestUserSettings.USE_NEXUS_BOX
        )
        source_box.setCurrentValue(ProviderPreference.OnlyNexusMods)
        use_nexus_box.setChecked(True)

        # when / then
        with pytest.raises(ConfigValidationError, match="login to Nexus Mods"):
            user_settings.validate()

    def test_validate_accepts_disabled_nexus_mods(
        self, user_settings: UserSettings
    ) -> None:
        """
        Tests that `validate` does not require a login when Nexus Mods is disabled.
        """

        # given
        source_box: EnumDropdown[ProviderPreference] = Utils.get_private_field(
            user_settings, *TestUserSettings.SOURCE_BOX
        )
        use_nexus_box: QCheckBox = Utils.get_private_field(
            user_settings, *TestUserSettings.USE_NEXUS_BOX
        )
        source_box.setCurrentValue(ProviderPreference.OnlyNexusMods)
        use_nexus_box.setChecked(False)

        # when
        user_settings.validate()

        # then
        assert not use_nexus_box.isChecked()

    def test_apply_clears_credentials_when_nexus_mods_disabled(
        self, tmp_path: Path, qtbot: QtBot
    ) -> None:
        """
        Tests that `apply` removes the Nexus Mods credentials when Nexus Mods is
        disabled.
        """

        # given
        user_config: UserConfig = DataFactory.user_config(use_nexus_mods=True)
        user_config.api_key = "key"
        user_config.nexus_website_session = "session"
        user_config_manager: ConfigManager[UserConfig] = DataFactory.config_manager(
            user_config, tmp_path
        )
        user_settings = UserSettings(user_config_manager)
        qtbot.addWidget(user_settings)
        use_nexus_box: QCheckBox = Utils.get_private_field(
            user_settings, *TestUserSettings.USE_NEXUS_BOX
        )
        use_nexus_box.setChecked(False)

        # when
        user_settings.apply()

        # then
        assert not user_config_manager.config.use_nexus_mods
        assert user_config_manager.config.api_key is None
        assert user_config_manager.config.nexus_website_session is None

    @pytest.mark.parametrize("use_nexus_mods", [True, False])
    def test_nexus_login_enabled_state(
        self, user_settings: UserSettings, use_nexus_mods: bool
    ) -> None:
        """
        Tests that the Nexus Mods login row follows the state of the checkbox.
        """

        # given
        use_nexus_box: QCheckBox = Utils.get_private_field(
            user_settings, *TestUserSettings.USE_NEXUS_BOX
        )
        nexus_login_row_label: QLabel = Utils.get_private_field(
            user_settings, *TestUserSettings.NEXUS_LOGIN_ROW_LABEL
        )
        nexus_login_button: QPushButton = Utils.get_private_field(
            user_settings, *TestUserSettings.NEXUS_LOGIN_BUTTON
        )
        use_nexus_box.setChecked(not use_nexus_mods)

        # when
        use_nexus_box.setChecked(use_nexus_mods)

        # then
        assert nexus_login_row_label.isEnabled() == use_nexus_mods
        assert nexus_login_button.isEnabled() == use_nexus_mods
