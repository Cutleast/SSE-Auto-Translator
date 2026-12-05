"""
Copyright (c) Cutleast
"""

from typing import Optional

import pytest

from core.config.user_config import UserConfig


class TestUserConfig:
    """
    Tests `core.config.user_config.UserConfig`.
    """

    @pytest.mark.parametrize(
        "raw_api_key, expected_api_key",
        [("", None), ("   ", None), (None, None), ("key", "key")],
    )
    def test_api_key_normalization(
        self, raw_api_key: Optional[str], expected_api_key: Optional[str]
    ) -> None:
        """
        Tests that empty API keys from older configurations are loaded as None.

        Args:
            raw_api_key (Optional[str]): The raw API key in the configuration.
            expected_api_key (Optional[str]): The expected loaded API key.
        """

        # when
        user_config: UserConfig = UserConfig.model_validate(
            {"language": "German", "api_key": raw_api_key}
        )

        # then
        assert user_config.api_key == expected_api_key
