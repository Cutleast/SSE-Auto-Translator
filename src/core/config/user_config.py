"""
Copyright (c) Cutleast
"""

from typing import Annotated, Optional, override

from cutleast_core_lib.core.config.base_config import BaseConfig
from mod_manager_lib.core.mod_manager.modorganizer.instance_info import (
    MO2InstanceInfo,
)
from mod_manager_lib.core.mod_manager.vortex.profile_info import ProfileInfo
from pydantic import Field, field_validator

from core.translation_provider.provider_preference import ProviderPreference
from core.utilities.game_language import GameLanguage


class UserConfig(BaseConfig):
    """
    Class for user settings.
    """

    language: GameLanguage
    """Target language of the game."""

    use_nexus_mods: bool = True
    """Whether Nexus Mods is used for online features like scanning and downloading."""

    api_key: Annotated[Optional[str], BaseConfig.PropertyMarker.ExcludeFromLogging] = (
        None
    )
    """API key for Nexus Mods or None if the user is not logged in."""

    nexus_website_session: Annotated[
        Optional[str], BaseConfig.PropertyMarker.ExcludeFromLogging
    ] = None
    """Windows-user-encrypted website session associated with the Nexus API key."""

    mod_instance: Optional[MO2InstanceInfo | ProfileInfo] = Field(
        default=None, alias="modinstance", discriminator="mod_manager"
    )
    """Mod instance to load."""

    use_masterlist: bool = True
    """Whether to use the masterlist."""

    provider_preference: ProviderPreference = ProviderPreference.OnlyNexusMods
    """Preferred translation provider."""

    use_dynamic_string_distributor: bool = True
    """
    Whether to export strings from plugin files in the DynamicStringDistributor format.
    """

    author_blacklist: list[str] = []
    """List of authors to ignore when scanning for translations."""

    modfile_ignorelist: list[str] = []
    """List of modfiles that are completely ignored."""

    parse_bsa_archives: bool = True
    """Whether to parse the BSA archives of a modlist."""

    @field_validator("api_key", mode="before")
    @classmethod
    def _empty_api_key_to_none(cls, value: object) -> object:
        """
        Converts empty API keys from older configurations to None.

        Args:
            value (object): The raw value of the field.

        Returns:
            object: None if the value is an empty string, otherwise the unchanged value.
        """

        if isinstance(value, str) and not value.strip():
            return None

        return value

    @staticmethod
    def create() -> UserConfig:
        """
        Creates a new blank user config. Explicitely setting the attributes is strongly
        recommended.

        Returns:
            UserConfig: The created user config
        """

        return UserConfig(language=GameLanguage.German)

    @override
    @staticmethod
    def get_config_name() -> str:
        return "user/config.json"
