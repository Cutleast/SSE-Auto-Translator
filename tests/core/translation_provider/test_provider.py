"""
Copyright (c) Cutleast
"""

from unittest.mock import MagicMock

import pytest
from pytest_mock import MockerFixture

from core.config.user_config import UserConfig
from core.masterlist.masterlist import Masterlist
from core.masterlist.masterlist_entry import MasterlistEntry
from core.masterlist.route_target import RouteTarget
from core.translation_provider.mod_id import ModId
from core.translation_provider.nm_api.nxm_id import NxmModId
from core.translation_provider.provider import TranslationProvider
from core.translation_provider.provider_preference import ProviderPreference
from core.translation_provider.source import Source
from tests.setup.data_factory import DataFactory


class TestTranslationProvider:
    """
    Tests `core.translation_provider.provider.TranslationProvider`.
    """

    @pytest.fixture
    def unavailable_provider(self, mocker: MockerFixture) -> TranslationProvider:
        """
        Creates a translation provider without an available API.

        Args:
            mocker (MockerFixture): Fixture for mocking dependencies.

        Returns:
            TranslationProvider: Translation provider without initialized APIs.
        """

        user_config: UserConfig = DataFactory.user_config(use_nexus_mods=True)
        user_config.provider_preference = ProviderPreference.OnlyNexusMods
        mocker.patch(
            "core.translation_provider.provider_manager.NexusModsApi",
            side_effect=RuntimeError,
        )

        return TranslationProvider(user_config)

    def test_reports_unavailable_providers(
        self, unavailable_provider: TranslationProvider
    ) -> None:
        """
        Tests availability reporting when provider initialization fails.

        Args:
            unavailable_provider (TranslationProvider): Provider under test.
        """

        # then
        assert not unavailable_provider.is_available
        assert not unavailable_provider.is_source_available(Source.NexusMods)
        assert not unavailable_provider.is_source_available(Source.Confrerie)

    def test_skips_nexus_mods_when_disabled(self, mocker: MockerFixture) -> None:
        """
        Tests that no Nexus Mods API is created when Nexus Mods is disabled.

        Args:
            mocker (MockerFixture): Fixture for mocking dependencies.
        """

        # given
        user_config: UserConfig = DataFactory.user_config(use_nexus_mods=False)
        user_config.provider_preference = ProviderPreference.OnlyNexusMods
        nm_api_mock: MagicMock = mocker.patch(
            "core.translation_provider.provider_manager.NexusModsApi"
        )

        # when
        provider = TranslationProvider(user_config)

        # then
        nm_api_mock.assert_not_called()
        assert not provider.is_available
        assert not provider.is_source_available(Source.NexusMods)

    def test_uses_only_confrerie_when_nexus_mods_disabled(
        self, mocker: MockerFixture
    ) -> None:
        """
        Tests that Confrérie stays available when Nexus Mods is disabled.

        Args:
            mocker (MockerFixture): Fixture for mocking dependencies.
        """

        # given
        user_config: UserConfig = DataFactory.user_config(use_nexus_mods=False)
        user_config.provider_preference = ProviderPreference.PreferNexusMods
        mocker.patch("core.translation_provider.provider_manager.NexusModsApi")
        mocker.patch("core.translation_provider.provider_manager.CDTApi")

        # when
        provider = TranslationProvider(user_config)

        # then
        assert provider.is_available
        assert provider.is_source_available(Source.Confrerie)
        assert not provider.is_source_available(Source.NexusMods)

    def test_remove_provider(self, mocker: MockerFixture) -> None:
        """
        Tests that a removed provider is no longer available.

        Args:
            mocker (MockerFixture): Fixture for mocking dependencies.
        """

        # given
        user_config: UserConfig = DataFactory.user_config(use_nexus_mods=True)
        user_config.provider_preference = ProviderPreference.OnlyNexusMods
        mocker.patch("core.translation_provider.provider_manager.NexusModsApi")
        provider = TranslationProvider(user_config)
        assert provider.is_source_available(Source.NexusMods)

        # when
        provider.remove_source(Source.NexusMods)

        # then
        assert not provider.is_available
        assert not provider.is_source_available(Source.NexusMods)

    def test_get_translations_skips_routes_to_unavailable_sources(
        self, mocker: MockerFixture
    ) -> None:
        """
        Tests that masterlist routes to unavailable sources are ignored.

        Args:
            mocker (MockerFixture): Fixture for mocking dependencies.
        """

        # given
        user_config: UserConfig = DataFactory.user_config(use_nexus_mods=False)
        user_config.provider_preference = ProviderPreference.PreferNexusMods
        cdt_api_mock: MagicMock = mocker.patch(
            "core.translation_provider.provider_manager.CDTApi"
        )
        cdt_api_mock.return_value.get_translations.return_value = []
        provider = TranslationProvider(user_config)
        masterlist = Masterlist(
            entries={
                "test.esp": MasterlistEntry(
                    type=MasterlistEntry.Type.Route,
                    targets=[RouteTarget(mod_id=1, source=Source.NexusMods)],
                )
            }
        )

        # when
        translations: dict[Source, list[ModId]] = provider.get_translations(
            NxmModId(mod_id=2), "Test.esp", "French", masterlist, []
        )

        # then
        assert translations == {}

    def test_creates_nexus_mods_api_without_api_key(self, mocker: MockerFixture) -> None:
        """
        Tests that the Nexus Mods API is created without login when no API key is set,
        so that the login can be requested at startup.

        Args:
            mocker (MockerFixture): Fixture for mocking dependencies.
        """

        # given
        user_config: UserConfig = DataFactory.user_config(use_nexus_mods=True)
        user_config.provider_preference = ProviderPreference.OnlyNexusMods
        nm_api_mock: MagicMock = mocker.patch(
            "core.translation_provider.provider_manager.NexusModsApi"
        )

        # when
        provider = TranslationProvider(user_config)

        # then
        assert provider.is_source_available(Source.NexusMods)
        nm_api_mock.return_value.set_api_key.assert_not_called()
