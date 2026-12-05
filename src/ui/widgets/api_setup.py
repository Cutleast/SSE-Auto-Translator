"""
Copyright (c) Cutleast
"""

from typing import Optional, override

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .nexus_login_dialog import NexusLoginDialog


class ApiSetup(QWidget):
    """
    Widget for logging into Nexus Mods via the browser (Single-Sign-On).
    """

    valid_signal = Signal(bool)
    """
    Signal emitted when the validity of the login changes.

    Args:
        bool: Whether a valid login was obtained.
    """

    is_valid: bool
    """Whether a valid login was obtained."""

    api_key: Optional[str]
    """The API key returned by the login."""

    website_session: Optional[str]
    """The encrypted website session returned by the shared SSO login."""

    __sso_button: QPushButton

    @override
    def __init__(self) -> None:
        super().__init__()

        self.is_valid = False
        self.api_key = None
        self.website_session = None

        self.__init_ui()

        self.__sso_button.clicked.connect(self.__start_sso)

    def __init_ui(self) -> None:
        vlayout = QVBoxLayout()
        vlayout.setContentsMargins(0, 0, 0, 0)
        vlayout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setLayout(vlayout)
        self.setMinimumWidth(600)

        api_help_label = QLabel(
            self.tr(
                "In order to get translations from Nexus Mods this tool needs access "
                "to the Nexus Mods API and website. Login to Nexus Mods via your "
                "browser to grant access."
            )
        )
        api_help_label.setWordWrap(True)
        vlayout.addWidget(api_help_label)

        vlayout.addSpacing(10)

        self.__sso_button = QPushButton(
            self.tr("Click here to login to Nexus Mods via browser")
        )
        self.__sso_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        vlayout.addWidget(self.__sso_button, stretch=1)

    def __start_sso(self) -> None:
        dialog = NexusLoginDialog(self)
        try:
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            self.api_key = dialog.api_key
            self.website_session = dialog.website_session
        finally:
            dialog.deleteLater()

        self.__sso_button.setText(self.tr("Successfully logged into Nexus Mods"))
        self.__sso_button.setDisabled(True)
        self.is_valid = True
        self.valid_signal.emit(True)
