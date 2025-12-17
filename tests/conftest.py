"""Pytest configuration and shared fixtures."""

import os

import pytest
import responses

os.environ.setdefault("PROTECTRON_ENVIRONMENT", "test")


@pytest.fixture(autouse=True)
def reset_responses():
    """Reset responses mock after each test."""
    yield
    responses.reset()


@pytest.fixture
def valid_api_key():
    """Return a valid test API key."""
    return "pk_test_abcdefghijklmnopqrstuvwxyz"


@pytest.fixture
def valid_agent_id():
    """Return a valid agent ID."""
    return "agt_123456789012"


@pytest.fixture
def test_config(valid_api_key, valid_agent_id):
    """Create a test configuration."""
    from protectron.config import ProtectronConfig

    return ProtectronConfig(
        api_key=valid_api_key,
        agent_id=valid_agent_id,
        base_url="https://api.test.protectron.ai",
        environment="development",
    )


@pytest.fixture
def mock_transport(test_config):
    """Create a mock transport."""
    from unittest.mock import MagicMock

    from protectron.transport import Transport

    transport = MagicMock(spec=Transport)
    transport.config = test_config
    transport.is_closed = False
    transport.send_batch.return_value = True
    transport.get_agent_status.return_value = {"lifecycle_status": "active"}
    transport.check_hitl_required.return_value = {"required": False}
    return transport


@pytest.fixture
def mock_api_responses(valid_agent_id):
    """Context manager that mocks all standard API endpoints."""
    with responses.RequestsMock() as rsps:
        base_url = "https://api.test.protectron.ai"

        rsps.add(
            responses.POST,
            f"{base_url}/v1/agents/{valid_agent_id}/events/batch",
            json={"success": True},
            status=200,
        )

        rsps.add(
            responses.GET,
            f"{base_url}/v1/agents/{valid_agent_id}/status",
            json={"lifecycle_status": "active", "sdk_connected": True},
            status=200,
        )

        rsps.add(
            responses.POST,
            f"{base_url}/v1/agents/{valid_agent_id}/hitl/check",
            json={"required": False},
            status=200,
        )

        rsps.add(
            responses.POST,
            f"{base_url}/v1/agents/{valid_agent_id}/hitl/request",
            json={"request_id": "req_test123"},
            status=200,
        )

        yield rsps
