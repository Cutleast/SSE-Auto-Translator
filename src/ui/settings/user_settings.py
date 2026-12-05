"""
Copyright (c) Cutleast
"""

from typing import Optional, cast, override

from cutleast_core_lib.core.config.exceptions import ConfigValidationError
from cutleast_core_lib.ui.settings.settings_page import SettingsPage
from cutleast_core_lib.ui.widgets.enum_dropdown import EnumDropdown
from cutleast_core_lib.ui.widgets.link_button import LinkButton
from mod_manager_lib.core.game_service import GameService
from mod_manager_lib.core.mod_manager.modorganizer.instance_info import MO2InstanceInfo
from mod_manager_lib.core.mod_manager.vortex.profile_info import ProfileInfo
from mod_manager_lib.ui.instance_selector.instance_selector_widget import (
    InstanceSelectorWidget,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.config.user_config import UserConfig
from core.translation_provider.provider_preference import ProviderPreference
from core.utilities.constants import GAME_ID
from core.utilities.game_language import GameLanguage
from ui.widgets.nexus_login_dialog import NexusLoginDialog

from .blacklist_dialog import BlacklistDialog


class UserSettings(SettingsPage[UserConfig]):
    """
    Page for user settings.
    """

    __vlayout: QVBoxLayout

    __lang_box: EnumDropdown[GameLanguage]
    __source_label: QLabel
    __source_box: EnumDropdown[ProviderPreference]
    __use_nexus_box: QCheckBox
    __nexus_login_row_label: QLabel
    __nexus_login_label: QLabel
    __nexus_login_button: QPushButton
    __api_key: Optional[str]
    __website_session: Optional[str]
    __masterlist_box: QCheckBox

    __modinstance_selector: InstanceSelectorWidget
    __parse_bsas_checkbox: QCheckBox

    __author_blacklist: list[str]

    @override
    def _init_ui(self) -> None:
        self.__api_key = self._config.api_key
        self.__website_session = self._config.nexus_website_session

        scroll_widget = QWidget()
        self.setWidget(scroll_widget)

        self.__vlayout = QVBoxLayout()
        self.__vlayout.setContentsMargins(4, 0, 4, 0)
        scroll_widget.setLayout(self.__vlayout)

        self.__init_translations_settings()
        self.__init_instance_settings()

        self.__vlayout.addStretch(1)

        self.__author_blacklist = self._config.author_blacklist.copy()

    def __init_translations_settings(self) -> None:
        translations_group = QGroupBox(self.tr("Translations"))
        self.__vlayout.addWidget(translations_group)
        translations_flayout = QFormLayout()
        translations_group.setLayout(translations_flayout)

        self.__lang_box = EnumDropdown(GameLanguage, self._config.language)
        self.__lang_box.installEventFilter(self)
        self.__lang_box.currentValueChanged.connect(self.__on_lang_change)
        self.__lang_box.currentValueChanged.connect(lambda _: self.changed_signal.emit())
        self.__lang_box.currentValueChanged.connect(
            lambda _: self.restart_required_signal.emit()
        )
        translations_flayout.addRow("*" + self.tr("Game language"), self.__lang_box)

        self.__source_label = QLabel("*" + self.tr("Translation source"))
        self.__source_label.setEnabled(self._config.language == GameLanguage.French)

        self.__source_box = EnumDropdown(
            ProviderPreference, self._config.provider_preference
        )
        self.__source_box.installEventFilter(self)
        self.__source_box.currentValueChanged.connect(
            lambda _: self.changed_signal.emit()
        )
        self.__source_box.currentValueChanged.connect(
            lambda _: self.restart_required_signal.emit()
        )
        self.__source_box.setEnabled(self._config.language == GameLanguage.French)
        translations_flayout.addRow(self.__source_label, self.__source_box)

        self.__init_nexus_settings(translations_flayout)

        self.__masterlist_box = QCheckBox()
        self.__masterlist_box.setText(
            self.tr("Use global masterlist from GitHub repository (recommended)")
        )
        self.__masterlist_box.setChecked(self._config.use_masterlist)
        self.__masterlist_box.stateChanged.connect(lambda _: self.changed_signal.emit())
        open_masterlist_button = LinkButton(
            "https://github.com/Cutleast/SSE-Auto-Translator/tree/master/masterlists",
            self.tr("Open masterlist (in browser)"),
        )
        translations_flayout.addRow(self.__masterlist_box, open_masterlist_button)

        author_blacklist_button = QPushButton(
            self.tr("Open translation author blacklist...")
        )
        author_blacklist_button.clicked.connect(self.__open_author_blacklist)
        translations_flayout.addRow(author_blacklist_button)

    def __init_nexus_settings(self, translations_flayout: QFormLayout) -> None:
        """
        Initializes the settings for the Nexus Mods login.

        Args:
            translations_flayout (QFormLayout): Layout to add the settings to.
        """

        self.__use_nexus_box = QCheckBox(
            self.tr(
                "Use Nexus Mods for online features (scanning and downloading "
                "translations)"
            )
        )
        self.__use_nexus_box.setChecked(self._config.use_nexus_mods)
        self.__use_nexus_box.stateChanged.connect(lambda _: self.changed_signal.emit())
        self.__use_nexus_box.stateChanged.connect(
            lambda _: self.restart_required_signal.emit()
        )
        self.__use_nexus_box.stateChanged.connect(
            lambda _: self.__update_nexus_login_state()
        )
        translations_flayout.addRow(self.__use_nexus_box)

        nexus_login_hlayout = QHBoxLayout()
        self.__nexus_login_label = QLabel()
        nexus_login_hlayout.addWidget(self.__nexus_login_label, 1)
        self.__nexus_login_button = QPushButton(self.tr("Login to Nexus Mods..."))
        self.__nexus_login_button.clicked.connect(self.__start_nexus_login)
        nexus_login_hlayout.addWidget(self.__nexus_login_button)
        self.__nexus_login_row_label = QLabel(self.tr("Nexus Mods login"))
        translations_flayout.addRow(self.__nexus_login_row_label, nexus_login_hlayout)

        self.__update_nexus_login_state()

    def __update_nexus_login_state(self) -> None:
        """
        Updates the Nexus Mods login status label and button.
        """

        enabled: bool = self.__use_nexus_box.isChecked()
        self.__nexus_login_row_label.setEnabled(enabled)
        self.__nexus_login_label.setEnabled(enabled)
        self.__nexus_login_button.setEnabled(enabled)

        if self.__is_logged_in():
            self.__nexus_login_label.setText(self.tr("Logged in"))
        else:
            self.__nexus_login_label.setText(self.tr("Not logged in"))

    def __is_logged_in(self) -> bool:
        """
        Checks whether credentials for Nexus Mods are available.

        Returns:
            bool: Whether an API key and a website session are available.
        """

        return bool(self.__api_key and self.__website_session)

    def __init_instance_settings(self) -> None:
        instance_group = QGroupBox("*" + self.tr("Modlist"))
        self.__vlayout.addWidget(instance_group)
        instance_vlayout = QVBoxLayout()
        instance_group.setLayout(instance_vlayout)

        self.__modinstance_selector = InstanceSelectorWidget()
        self.__modinstance_selector.set_cur_game(GameService.get_game_by_id(GAME_ID))
        self.__modinstance_selector.set_cur_instance_data(self._config.mod_instance)
        self.__modinstance_selector.changed.connect(self.changed_signal.emit)
        self.__modinstance_selector.changed.connect(self.restart_required_signal.emit)
        instance_vlayout.addWidget(self.__modinstance_selector)

        self.__parse_bsas_checkbox = QCheckBox(
            self.tr(
                "Parse BSA archives (This may slow down app startup depending on the "
                "size of your modlist!)"
            )
        )
        self.__parse_bsas_checkbox.setChecked(self._config.parse_bsa_archives)
        self.__parse_bsas_checkbox.stateChanged.connect(
            lambda _: self.changed_signal.emit()
        )
        self.__parse_bsas_checkbox.stateChanged.connect(
            lambda _: self.restart_required_signal.emit()
        )
        instance_vlayout.addWidget(self.__parse_bsas_checkbox)

    def __on_lang_change(self, lang: GameLanguage) -> None:
        self.__source_label.setEnabled(lang == GameLanguage.French)
        self.__source_box.setEnabled(lang == GameLanguage.French)

        if lang == GameLanguage.French:
            self.__source_box.setCurrentValue(ProviderPreference.PreferNexusMods)
        else:
            self.__source_box.setCurrentValue(ProviderPreference.OnlyNexusMods)

    def __open_author_blacklist(self) -> None:
        dialog = BlacklistDialog(
            QApplication.activeModalWidget(), self.__author_blacklist
        )

        if (
            dialog.exec() == QDialog.DialogCode.Accepted
            and self.__author_blacklist != self._config.author_blacklist
        ):
            self.changed_signal.emit()

    def __start_nexus_login(self) -> None:
        dialog = NexusLoginDialog(QApplication.activeModalWidget())

        try:
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            api_key: Optional[str] = dialog.api_key
            website_session: Optional[str] = dialog.website_session
        finally:
            dialog.deleteLater()

        if not api_key or not website_session:
            return

        if api_key != self.__api_key or website_session != self.__website_session:
            self.__api_key = api_key
            self.__website_session = website_session
            self.__update_nexus_login_state()
            self.changed_signal.emit()
            self.restart_required_signal.emit()

    @override
    def validate(self) -> None:
        if (
            self.__use_nexus_box.isChecked()
            and self.__source_box.getCurrentValue() != ProviderPreference.OnlyConfrerie
            and not self.__is_logged_in()
        ):
            raise ConfigValidationError(
                self.tr(
                    "A login to Nexus Mods is required for using Nexus Mods! Login to "
                    "Nexus Mods or disable it."
                )
            )

    @override
    def apply(self) -> None:
        with self._config_manager.edit():
            self._config.language = self.__lang_box.getCurrentValue()
            self._config.use_nexus_mods = self.__use_nexus_box.isChecked()
            if self._config.use_nexus_mods:
                self._config.api_key = self.__api_key
                self._config.nexus_website_session = self.__website_session
            else:
                self._config.api_key = None
                self._config.nexus_website_session = None

            self._config.mod_instance = cast(
                Optional[MO2InstanceInfo | ProfileInfo],
                self.__modinstance_selector.get_cur_instance_data(),
            )
            self._config.use_masterlist = self.__masterlist_box.isChecked()
            self._config.provider_preference = self.__source_box.getCurrentValue()
            self._config.author_blacklist = self.__author_blacklist
            self._config.parse_bsa_archives = self.__parse_bsas_checkbox.isChecked()
