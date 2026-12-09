"""
Copyright (c) Cutleast

Run this script from the project's root folder to build the standalone executable in
`./dist`.
"""

import logging
import re
import shutil
from pathlib import Path
from typing import Any, Optional, override

from build_webview2_helper import build_helper
from cutleast_core_lib.builder.backends.cx_freeze_backend import CxFreezeBackend
from cutleast_core_lib.builder.build_config import BuildConfig
from cutleast_core_lib.builder.build_metadata import BuildMetadata
from cutleast_core_lib.builder.builder import Builder

QT_FOLDER: Path = Path("lib") / "PySide6"
"""The folder within the dist folder that contains the bundled Qt files."""

QT_PLUGINS_FOLDER: Path = QT_FOLDER / "plugins"
"""The folder within the dist folder that contains the bundled Qt plugins."""


class Backend(CxFreezeBackend):
    """
    Backend that injects the project version into the app module, excludes unused Qt
    modules and ships the native WebView2 login helper with the executable.
    """

    # this injects the version at, e.g. `APP_VERSION: str = "development"`
    VERSION_PATTERN: re.Pattern[str] = re.compile(r'(?<=APP_VERSION: str = ")[^"]+(?=")')

    EXCLUDED_QT_MODULES: list[str] = [
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineQuick",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtQuick",
        "PySide6.QtQuick3D",
        "PySide6.QtQuickControls2",
        "PySide6.QtQuickTest",
        "PySide6.QtQuickWidgets",
        "PySide6.QtQml",
        "PySide6.QtWebView",
        "PySide6.QtDataVisualization",
    ]
    """
    Qt modules that are not used, especially since the login runs in the native helper.
    """

    __helper_folder: Path

    @override
    def get_additional_build_options(
        self,
        main_module: Path,
        exe_stem: str,
        icon_path: Optional[Path],
        metadata: BuildMetadata,
    ) -> dict[str, Any]:
        return {
            "packages": ["bethkit", "openai"],
            "excludes": Backend.EXCLUDED_QT_MODULES,
            # extracts `lib/library.zip` into `lib/` because nested archives interfere
            # with some automated checks
            "no_compress": True,
        }

    @override
    def preprocess_source(self, source_folder: Path, metadata: BuildMetadata) -> None:
        self.__helper_folder = build_helper(source_folder.parent)

        app_module: Path = source_folder / "app.py"
        app_module.write_text(
            Backend.VERSION_PATTERN.sub(
                str(metadata.project_version), app_module.read_text(encoding="utf8")
            ),
            encoding="utf8",
        )
        self.log.info(
            f"Injected version '{metadata.project_version}' into '{app_module}'."
        )

    @override
    def build(
        self,
        main_module: Path,
        exe_stem: str,
        icon_path: Optional[Path],
        metadata: BuildMetadata,
    ) -> Path:
        dist_folder: Path = super().build(main_module, exe_stem, icon_path, metadata)
        shutil.copytree(self.__helper_folder, dist_folder / "webview2-helper" / "bin")

        return dist_folder


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)

    config = BuildConfig(
        exe_stem="SSE-AT",
        ext_resources_json=Path("res") / "ext_resources.json",
        icon_path=Path("res") / "icons" / "icon.ico",
        delete_list=[
            QT_FOLDER / "Qt6DataVisualization.dll",
            QT_FOLDER / "Qt6Pdf.dll",
            QT_FOLDER / "Qt6Qml.dll",
            QT_FOLDER / "Qt6QmlMeta.dll",
            QT_FOLDER / "Qt6QmlModels.dll",
            QT_FOLDER / "Qt6QmlWorkerScript.dll",
            QT_FOLDER / "Qt6Quick.dll",
            QT_FOLDER / "Qt6VirtualKeyboard.dll",
            QT_PLUGINS_FOLDER / "imageformats" / "qpdf.dll",
            QT_PLUGINS_FOLDER / "platforminputcontexts" / "qtvirtualkeyboardplugin.dll",
        ],
    )
    backend = Backend()
    builder = Builder(config, backend)

    builder.run()
