"""
Copyright (c) Cutleast
"""

import os
import shutil
from pathlib import Path

from core.file_source.archive_file_source import ArchiveFileSource

from ..core_test import CoreTest


class TestArchiveFileSource(CoreTest):
    """
    Tests `core.file_source.archive_file_source.ArchiveFileSource`.
    """

    ARCHIVE_NAME: str = "Wet and Cold SE - German.7z"
    """Name of the test archive in the test data folder."""

    PLUGIN_PATH: Path = Path("WetandCold.esp")
    """Path of a plugin in the test archive."""

    INTERFACE_FILE_PATH: Path = (
        Path("interface") / "translations" / "wetandcold_german.txt"
    )
    """Path of an interface file in the test archive."""

    def test_get_file_identifier_is_stable(
        self, data_folder: Path, tmp_path: Path
    ) -> None:
        """
        Tests that the identifier of an unchanged file in an archive is stable and uses
        the full digest length.
        """

        # given
        archive_path: Path = TestArchiveFileSource.__copy_archive(data_folder, tmp_path)
        file_path: Path = archive_path / TestArchiveFileSource.PLUGIN_PATH

        # when
        first_identifier: str = ArchiveFileSource(file_path).get_file_identifier()
        second_identifier: str = ArchiveFileSource(file_path).get_file_identifier()

        # then
        assert first_identifier == second_identifier
        assert len(first_identifier) == 16

    def test_get_file_identifier_differs_per_inner_path(
        self, data_folder: Path, tmp_path: Path
    ) -> None:
        """
        Tests that files in the same archive have different identifiers.
        """

        # given
        archive_path: Path = TestArchiveFileSource.__copy_archive(data_folder, tmp_path)
        plugin_source = ArchiveFileSource(
            archive_path / TestArchiveFileSource.PLUGIN_PATH
        )
        interface_source = ArchiveFileSource(
            archive_path / TestArchiveFileSource.INTERFACE_FILE_PATH
        )

        # when
        plugin_identifier: str = plugin_source.get_file_identifier()
        interface_identifier: str = interface_source.get_file_identifier()

        # then
        assert plugin_identifier != interface_identifier

    def test_get_file_identifier_ignores_inner_path_case(
        self, data_folder: Path, tmp_path: Path
    ) -> None:
        """
        Tests that the identifier of a file in an archive does not depend on the case of
        its inner path, because paths in archives are case-insensitive.
        """

        # given
        archive_path: Path = TestArchiveFileSource.__copy_archive(data_folder, tmp_path)
        lower_case_path: Path = (
            archive_path / str(TestArchiveFileSource.PLUGIN_PATH).lower()
        )

        # when
        identifier: str = ArchiveFileSource(
            archive_path / TestArchiveFileSource.PLUGIN_PATH
        ).get_file_identifier()
        lower_case_identifier: str = ArchiveFileSource(
            lower_case_path
        ).get_file_identifier()

        # then
        assert identifier == lower_case_identifier

    def test_get_file_identifier_changes_with_archive(
        self, data_folder: Path, tmp_path: Path
    ) -> None:
        """
        Tests that the identifier of a file in an archive changes when the archive is
        modified.
        """

        # given
        archive_path: Path = TestArchiveFileSource.__copy_archive(data_folder, tmp_path)
        file_path: Path = archive_path / TestArchiveFileSource.PLUGIN_PATH
        original_identifier: str = ArchiveFileSource(file_path).get_file_identifier()
        stat: os.stat_result = archive_path.stat()

        # when
        os.utime(archive_path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
        changed_identifier: str = ArchiveFileSource(file_path).get_file_identifier()

        # then
        assert changed_identifier != original_identifier

    @staticmethod
    def __copy_archive(data_folder: Path, tmp_path: Path) -> Path:
        """
        Copies the test archive to a temporary folder, so that its timestamp can be
        changed.

        Args:
            data_folder (Path): Path to the test data folder.
            tmp_path (Path): Path to the temporary folder of the test.

        Returns:
            Path: Path to the copied archive.
        """

        archive_path: Path = tmp_path / TestArchiveFileSource.ARCHIVE_NAME
        shutil.copy2(data_folder / TestArchiveFileSource.ARCHIVE_NAME, archive_path)

        return archive_path
