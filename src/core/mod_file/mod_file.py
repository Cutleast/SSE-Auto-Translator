"""
Copyright (c) Cutleast
"""

from __future__ import annotations

from abc import ABCMeta, abstractmethod
from pathlib import Path
from typing import override

from cutleast_core_lib.core.cache.cache import Cache
from cutleast_core_lib.core.utilities.reference_dict import ReferenceDict
from pydantic import BaseModel

from core.file_source.file_source_factory import FileSourceFactory
from core.mod_file.context import ModFileContext
from core.string.types import String, StringList
from core.translation_context.reference_resolver import ReferenceResolver
from core.utilities.filesystem import relative_data_path

from .translation_status import TranslationStatus


class ModFile(BaseModel, metaclass=ABCMeta):
    """
    Dataclass for translatable mod files.
    """

    name: str
    """
    The filename of this file.
    """

    full_path: Path
    """
    The full path to the file in its mod instance.
    """

    status: TranslationStatus = TranslationStatus.NoneStatus
    """
    Translation status of this file.
    """

    @property
    def path(self) -> Path:
        """
        Path of this file, relative to the game's "Data" folder.
        """

        return Path(relative_data_path(str(self.full_path)))

    @override
    def __hash__(self) -> int:
        return hash((self.name.lower(), str(self.full_path).lower()))

    @classmethod
    @abstractmethod
    def get_glob_patterns(cls, language: str) -> list[str]:
        """
        Returns the glob patterns for this file type.

        Args:
            language (str):
                Language to filter for (esp. relevant for interface translation files)

        Returns:
            list[str]: List of glob patterns
        """

    @classmethod
    @abstractmethod
    def can_be_in_bsas(cls) -> bool:
        """
        Returns whether this file type can occur in BSA archives.

        Returns:
            bool: Whether this file type can occur in BSA archives.
        """

    @Cache.persistent_cache(
        cache_subfolder=Path("modfile_strings"),
        id_generator=lambda self: self._get_cache_identifier(),
    )
    def get_strings(self) -> StringList:
        """
        Extracts and returns all strings from this file. Uses the current app's cache, if
        available.

        Returns:
            StringList: List of all strings from this file.
        """

        return self._extract_strings()

    def _get_cache_identifier(self) -> str:
        """
        Creates the identifier under which the strings of this file are cached.
        Subclasses whose strings depend on further files must include the identifiers
        of these files.

        Returns:
            str: Identifier of the file type and the file's current state.
        """

        file_identifier: str = FileSourceFactory.for_file_path(
            self.full_path
        ).get_file_identifier()

        return f"{type(self).__name__}-{file_identifier}"

    @abstractmethod
    def _extract_strings(self) -> StringList:
        """
        Extracts and returns all strings from this file.

        Returns:
            StringList: List of all strings from this file.
        """

    @abstractmethod
    def dump_strings(
        self,
        strings: StringList,
        output_folder: Path,
        use_dsd_format: bool,
        output_mod: bool = False,
    ) -> None:
        """
        Creates a copy of this mod file at a output folder with its strings replaced.

        Args:
            strings (StringList): Strings to insert into the file.
            output_folder (Path): Folder to output the file to.
            use_dsd_format (bool): Whether to use the Dynamic String Distributor format.
            output_mod (bool, optional):
                Whether the export is used in the output mod. May affect filenames.
                Defaults to False.
        """

    @classmethod
    @abstractmethod
    def get_string_contexts(
        cls,
        mod_file_path: Path,
        strings: StringList,
        all_strings: dict[Path, StringList],
    ) -> ReferenceDict[String, ModFileContext]:
        """
        Builds the mod file-specific context that can be derived from the strings alone,
        without reading the mod file itself.

        Args:
            mod_file_path (Path):
                Path of the mod file containing the strings, relative to the game's
                "Data" folder.
            strings (StringList): Strings to build the context for.
            all_strings (dict[Path, StringList]):
                All strings of the edited translation per mod file path.

        Returns:
            ReferenceDict[String, ModFileContext]: The context for each string.
        """

    def get_contexts(
        self,
        strings: StringList,
        all_strings: dict[Path, StringList],
        resolver: ReferenceResolver,
    ) -> ReferenceDict[String, ModFileContext]:
        """
        Builds the mod file-specific context for strings of this mod file. Subclasses may
        read the mod file for additional context.

        Args:
            strings (StringList): Strings to build the context for.
            all_strings (dict[Path, StringList]):
                All strings of the edited translation per mod file path.
            resolver (ReferenceResolver):
                Resolver for records referenced by the mod file.

        Returns:
            ReferenceDict[String, ModFileContext]: The context for each string.
        """

        return self.get_string_contexts(self.path, strings, all_strings)
