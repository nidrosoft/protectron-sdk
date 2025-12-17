"""Tests for ID generation utilities."""

import pytest

from protectron.utils.ids import (
    generate_event_id,
    generate_request_id,
    generate_session_id,
    generate_span_id,
    generate_trace_id,
    validate_agent_id,
    validate_event_id,
    validate_id,
    validate_session_id,
    validate_span_id,
    validate_trace_id,
)


class TestIdGeneration:
    """Tests for ID generation functions."""

    def test_generate_event_id(self):
        """Test event ID generation."""
        event_id = generate_event_id()
        assert event_id.startswith("evt_")
        assert len(event_id) == 20  # evt_ + 16 chars

    def test_generate_trace_id(self):
        """Test trace ID generation."""
        trace_id = generate_trace_id()
        assert trace_id.startswith("trace_")
        assert len(trace_id) == 30  # trace_ + 24 chars

    def test_generate_span_id(self):
        """Test span ID generation."""
        span_id = generate_span_id()
        assert span_id.startswith("span_")
        assert len(span_id) == 21  # span_ + 16 chars

    def test_generate_session_id(self):
        """Test session ID generation."""
        session_id = generate_session_id()
        assert session_id.startswith("sess_")
        assert len(session_id) == 17  # sess_ + 12 chars

    def test_generate_request_id(self):
        """Test request ID generation."""
        request_id = generate_request_id()
        assert request_id.startswith("req_")
        assert len(request_id) == 20  # req_ + 16 chars

    def test_ids_are_unique(self):
        """Test that generated IDs are unique."""
        ids = [generate_event_id() for _ in range(100)]
        assert len(set(ids)) == 100

    def test_ids_contain_valid_chars(self):
        """Test that IDs only contain valid characters."""
        valid_chars = set(
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        )
        for _ in range(10):
            event_id = generate_event_id()
            suffix = event_id[4:]  # Remove prefix
            assert all(c in valid_chars for c in suffix)


class TestIdValidation:
    """Tests for ID validation functions."""

    def test_validate_id_valid(self):
        """Test validating valid IDs."""
        assert validate_id("evt_abcdefgh12345678", "evt_") is True
        assert validate_id("trace_abcdefghijklmnopqrstuvwx", "trace_") is True

    def test_validate_id_invalid_prefix(self):
        """Test validating IDs with wrong prefix."""
        assert validate_id("evt_abcdefgh12345678", "trace_") is False
        assert validate_id("wrong_abcdefgh12345678", "evt_") is False

    def test_validate_id_too_short(self):
        """Test validating IDs that are too short."""
        assert validate_id("evt_abc", "evt_") is False
        assert validate_id("evt_1234567", "evt_") is False

    def test_validate_id_empty(self):
        """Test validating empty IDs."""
        assert validate_id("", "evt_") is False
        assert validate_id(None, "evt_") is False  # type: ignore

    def test_validate_id_invalid_chars(self):
        """Test validating IDs with invalid characters."""
        assert validate_id("evt_abc!@#$%^&*()", "evt_") is False
        assert validate_id("evt_abc def ghij", "evt_") is False

    def test_validate_event_id(self):
        """Test event ID validation."""
        assert validate_event_id("evt_abcdefgh12345678") is True
        assert validate_event_id("trace_abcdefgh12345678") is False

    def test_validate_trace_id(self):
        """Test trace ID validation."""
        assert validate_trace_id("trace_abcdefghijklmnopqrstuvwx") is True
        assert validate_trace_id("evt_abcdefgh12345678") is False

    def test_validate_span_id(self):
        """Test span ID validation."""
        assert validate_span_id("span_abcdefgh12345678") is True
        assert validate_span_id("evt_abcdefgh12345678") is False

    def test_validate_session_id(self):
        """Test session ID validation."""
        assert validate_session_id("sess_abcdefgh1234") is True
        assert validate_session_id("evt_abcdefgh12345678") is False

    def test_validate_agent_id(self):
        """Test agent ID validation."""
        assert validate_agent_id("agt_123456789012") is True
        assert validate_agent_id("evt_abcdefgh12345678") is False
