"""Tests for transport module."""

import gzip
import json
from unittest.mock import MagicMock, patch

import pytest
import responses

from protectron.config import ProtectronConfig
from protectron.events import Event, EventType
from protectron.exceptions import (
    AuthenticationError,
    RateLimitError,
    ServerError,
    TransportError,
)
from protectron.transport import Transport, with_retry


@pytest.fixture
def test_config():
    """Create a test configuration."""
    return ProtectronConfig(
        api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
        agent_id="agt_123456789012",
        base_url="https://api.test.protectron.ai",
        environment="development",
        compression_threshold=10,  # Low threshold for testing
    )


@pytest.fixture
def transport(test_config):
    """Create a transport instance."""
    t = Transport(test_config)
    yield t
    t.close()


@pytest.fixture
def sample_event():
    """Create a sample event."""
    return Event(
        event_type=EventType.ACTION_COMPLETED,
        agent_id="agt_123456789012",
        event_name="test_action",
    )


class TestWithRetry:
    """Tests for with_retry decorator."""

    def test_retry_on_transport_error(self):
        """Test retry on TransportError."""
        call_count = 0

        @with_retry(max_attempts=3, base_delay=0.01)
        def flaky_function():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise TransportError("Network error")
            return "success"

        result = flaky_function()
        assert result == "success"
        assert call_count == 3

    def test_retry_on_server_error(self):
        """Test retry on ServerError."""
        call_count = 0

        @with_retry(max_attempts=3, base_delay=0.01)
        def flaky_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ServerError("Server error")
            return "success"

        result = flaky_function()
        assert result == "success"
        assert call_count == 2

    def test_no_retry_on_auth_error(self):
        """Test no retry on AuthenticationError."""
        call_count = 0

        @with_retry(max_attempts=3, base_delay=0.01)
        def auth_failing_function():
            nonlocal call_count
            call_count += 1
            raise AuthenticationError("Invalid key")

        with pytest.raises(AuthenticationError):
            auth_failing_function()

        assert call_count == 1

    def test_no_retry_on_rate_limit(self):
        """Test no retry on RateLimitError."""
        call_count = 0

        @with_retry(max_attempts=3, base_delay=0.01)
        def rate_limited_function():
            nonlocal call_count
            call_count += 1
            raise RateLimitError("Rate limited", retry_after=60)

        with pytest.raises(RateLimitError):
            rate_limited_function()

        assert call_count == 1

    def test_max_attempts_exceeded(self):
        """Test that error is raised after max attempts."""
        call_count = 0

        @with_retry(max_attempts=3, base_delay=0.01)
        def always_failing():
            nonlocal call_count
            call_count += 1
            raise TransportError("Always fails")

        with pytest.raises(TransportError):
            always_failing()

        assert call_count == 3


class TestTransport:
    """Tests for Transport class."""

    def test_transport_initialization(self, test_config):
        """Test transport initialization."""
        transport = Transport(test_config)
        assert transport.config == test_config
        assert transport.is_closed is False
        transport.close()

    def test_transport_headers(self, transport, test_config):
        """Test that transport sets correct headers."""
        headers = transport._session.headers
        assert "Bearer" in headers["Authorization"]
        assert headers["Content-Type"] == "application/json"
        assert "protectron-sdk-python" in headers["User-Agent"]
        assert headers["X-Agent-ID"] == test_config.agent_id

    @responses.activate
    def test_send_batch_success(self, transport, sample_event):
        """Test successful batch send."""
        responses.add(
            responses.POST,
            f"{transport.config.base_url}/v1/agents/{transport.config.agent_id}/events/batch",
            json={"success": True},
            status=200,
        )

        result = transport.send_batch([sample_event])
        assert result is True

    @responses.activate
    def test_send_batch_empty(self, transport):
        """Test sending empty batch."""
        result = transport.send_batch([])
        assert result is True

    @responses.activate
    def test_send_batch_auth_error(self, transport, sample_event):
        """Test batch send with auth error."""
        responses.add(
            responses.POST,
            f"{transport.config.base_url}/v1/agents/{transport.config.agent_id}/events/batch",
            json={"error": {"message": "Invalid API key"}},
            status=401,
        )

        with pytest.raises(AuthenticationError):
            transport.send_batch([sample_event])

    @responses.activate
    def test_send_batch_rate_limit(self, transport, sample_event):
        """Test batch send with rate limit."""
        responses.add(
            responses.POST,
            f"{transport.config.base_url}/v1/agents/{transport.config.agent_id}/events/batch",
            json={"error": {"message": "Rate limited"}},
            status=429,
            headers={"Retry-After": "30"},
        )

        with pytest.raises(RateLimitError) as exc_info:
            transport.send_batch([sample_event])

        assert exc_info.value.retry_after == 30

    @responses.activate
    def test_send_batch_server_error(self, transport, sample_event):
        """Test batch send with server error."""
        responses.add(
            responses.POST,
            f"{transport.config.base_url}/v1/agents/{transport.config.agent_id}/events/batch",
            json={"error": {"message": "Internal error"}},
            status=500,
        )

        with pytest.raises(ServerError):
            transport.send_batch([sample_event])

    @responses.activate
    def test_get_agent_status(self, transport):
        """Test getting agent status."""
        responses.add(
            responses.GET,
            f"{transport.config.base_url}/v1/agents/{transport.config.agent_id}/status",
            json={"lifecycle_status": "active", "sdk_connected": True},
            status=200,
        )

        status = transport.get_agent_status()
        assert status["lifecycle_status"] == "active"

    @responses.activate
    def test_check_hitl_required(self, transport):
        """Test checking HITL requirement."""
        responses.add(
            responses.POST,
            f"{transport.config.base_url}/v1/agents/{transport.config.agent_id}/hitl/check",
            json={"required": True, "rule_id": "rule_123"},
            status=200,
        )

        result = transport.check_hitl_required("action", {"context": "data"})
        assert result["required"] is True

    @responses.activate
    def test_request_hitl_approval(self, transport):
        """Test requesting HITL approval."""
        responses.add(
            responses.POST,
            f"{transport.config.base_url}/v1/agents/{transport.config.agent_id}/hitl/request",
            json={"request_id": "req_abc123"},
            status=200,
        )

        result = transport.request_hitl_approval("action", {"context": "data"}, 300)
        assert result["request_id"] == "req_abc123"

    @responses.activate
    def test_poll_hitl_status(self, transport):
        """Test polling HITL status."""
        responses.add(
            responses.GET,
            f"{transport.config.base_url}/v1/agents/{transport.config.agent_id}/hitl/req_abc123",
            json={"status": "approved", "reviewer": "admin@test.com"},
            status=200,
        )

        result = transport.poll_hitl_status("req_abc123")
        assert result["status"] == "approved"

    def test_close(self, test_config):
        """Test closing transport."""
        transport = Transport(test_config)
        assert transport.is_closed is False

        transport.close()
        assert transport.is_closed is True

        # Closing again should be safe
        transport.close()
        assert transport.is_closed is True

    def test_send_batch_when_closed(self, transport, sample_event):
        """Test that send_batch returns True when closed."""
        transport.close()
        result = transport.send_batch([sample_event])
        assert result is True

    def test_get_status_when_closed(self, transport):
        """Test that get_agent_status raises when closed."""
        transport.close()
        with pytest.raises(TransportError, match="closed"):
            transport.get_agent_status()


class TestCompression:
    """Tests for payload compression."""

    def test_compress_small_payload(self, transport):
        """Test that small payloads are not compressed."""
        payload = "small"
        body, headers = transport._compress(payload)

        assert body == payload.encode("utf-8")
        assert "Content-Encoding" not in headers

    def test_compress_large_payload(self, transport):
        """Test that large payloads are compressed."""
        payload = "x" * 1000  # Larger than threshold
        body, headers = transport._compress(payload)

        assert headers.get("Content-Encoding") == "gzip"
        # Verify it's valid gzip
        decompressed = gzip.decompress(body)
        assert decompressed.decode("utf-8") == payload
