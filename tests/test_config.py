"""Tests for configuration."""

import os
from unittest.mock import patch

import pytest

from protectron.config import ProtectronConfig


class TestProtectronConfig:
    """Tests for ProtectronConfig class."""

    def test_valid_config(self, valid_api_key, valid_agent_id):
        """Test valid configuration creation."""
        config = ProtectronConfig(
            api_key=valid_api_key,
            agent_id=valid_agent_id,
        )
        assert config.api_key == valid_api_key
        assert config.agent_id == valid_agent_id
        assert config.base_url == "https://api.protectron.ai"
        assert config.environment == "production"

    def test_test_api_key(self, valid_agent_id):
        """Test that test API key is recognized."""
        config = ProtectronConfig(
            api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
            agent_id=valid_agent_id,
        )
        assert config.is_test_mode is True

    def test_live_api_key(self, valid_agent_id):
        """Test that live API key is recognized."""
        config = ProtectronConfig(
            api_key="pk_live_abcdefghijklmnopqrstuvwxyz",
            agent_id=valid_agent_id,
        )
        assert config.is_test_mode is False

    def test_invalid_api_key_format(self, valid_agent_id):
        """Test that invalid API key format raises error."""
        with pytest.raises(ValueError, match="api_key must be"):
            ProtectronConfig(
                api_key="invalid_key",
                agent_id=valid_agent_id,
            )

    def test_missing_api_key(self, valid_agent_id):
        """Test that missing API key raises error."""
        with pytest.raises(ValueError, match="api_key is required"):
            ProtectronConfig(
                api_key="",
                agent_id=valid_agent_id,
            )

    def test_invalid_agent_id_format(self, valid_api_key):
        """Test that invalid agent ID format raises error."""
        with pytest.raises(ValueError, match="agent_id must be"):
            ProtectronConfig(
                api_key=valid_api_key,
                agent_id="invalid_agent",
            )

    def test_missing_agent_id(self, valid_api_key):
        """Test that missing agent ID raises error."""
        with pytest.raises(ValueError, match="agent_id is required"):
            ProtectronConfig(
                api_key=valid_api_key,
                agent_id="",
            )

    def test_invalid_environment(self, valid_api_key, valid_agent_id):
        """Test that invalid environment raises error."""
        with pytest.raises(ValueError, match="environment must be"):
            ProtectronConfig(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
                environment="invalid",
            )

    def test_valid_environments(self, valid_api_key, valid_agent_id):
        """Test all valid environments."""
        for env in ("production", "staging", "development"):
            config = ProtectronConfig(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
                environment=env,
            )
            assert config.environment == env

    def test_invalid_buffer_size(self, valid_api_key, valid_agent_id):
        """Test that negative buffer size raises error."""
        with pytest.raises(ValueError, match="buffer_size must be"):
            ProtectronConfig(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
                buffer_size=-1,
            )

    def test_invalid_batch_size(self, valid_api_key, valid_agent_id):
        """Test that invalid batch size raises error."""
        with pytest.raises(ValueError, match="batch_size must be"):
            ProtectronConfig(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
                batch_size=0,
            )

        with pytest.raises(ValueError, match="batch_size must be"):
            ProtectronConfig(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
                batch_size=501,
            )

    def test_from_env(self, valid_api_key, valid_agent_id):
        """Test creating config from environment variables."""
        with patch.dict(
            os.environ,
            {
                "PROTECTRON_API_KEY": valid_api_key,
                "PROTECTRON_AGENT_ID": valid_agent_id,
                "PROTECTRON_ENVIRONMENT": "staging",
                "PROTECTRON_DEBUG": "true",
            },
        ):
            config = ProtectronConfig.from_env()
            assert config.api_key == valid_api_key
            assert config.agent_id == valid_agent_id
            assert config.environment == "staging"
            assert config.debug is True

    def test_from_env_with_overrides(self, valid_api_key, valid_agent_id):
        """Test creating config from env with overrides."""
        with patch.dict(
            os.environ,
            {
                "PROTECTRON_API_KEY": valid_api_key,
                "PROTECTRON_AGENT_ID": valid_agent_id,
            },
        ):
            config = ProtectronConfig.from_env(environment="development")
            assert config.environment == "development"

    def test_is_production(self, valid_api_key, valid_agent_id):
        """Test is_production property."""
        config = ProtectronConfig(
            api_key=valid_api_key,
            agent_id=valid_agent_id,
            environment="production",
        )
        assert config.is_production is True

        config = ProtectronConfig(
            api_key=valid_api_key,
            agent_id=valid_agent_id,
            environment="development",
        )
        assert config.is_production is False

    def test_default_values(self, valid_api_key, valid_agent_id):
        """Test default configuration values."""
        config = ProtectronConfig(
            api_key=valid_api_key,
            agent_id=valid_agent_id,
        )
        assert config.buffer_size == 1000
        assert config.flush_interval == 5.0
        assert config.batch_size == 100
        assert config.retry_attempts == 3
        assert config.timeout == 30.0
        assert config.pii_redaction_enabled is True
        assert config.compression_enabled is True
        assert config.debug is False
