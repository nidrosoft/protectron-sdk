"""Tests for the main ProtectronAgent client."""

from unittest.mock import MagicMock, patch

import pytest

from protectron.client import ProtectronAgent
from protectron.events import EventStatus, EventType
from protectron.exceptions import AgentStoppedError


class TestProtectronAgent:
    """Tests for ProtectronAgent class."""

    @pytest.fixture
    def agent(self, valid_api_key, valid_agent_id):
        """Create a test agent with mocked transport."""
        with patch("protectron.client.Transport") as MockTransport:
            mock_transport = MagicMock()
            mock_transport.send_batch.return_value = True
            mock_transport.get_agent_status.return_value = {"lifecycle_status": "active"}
            mock_transport.check_hitl_required.return_value = {"required": False}
            mock_transport.is_closed = False
            MockTransport.return_value = mock_transport

            agent = ProtectronAgent(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
                environment="development",
                flush_interval=1000,  # Long interval to prevent auto-flush
            )
            yield agent
            agent.close()

    def test_initialization(self, valid_api_key, valid_agent_id):
        """Test agent initialization."""
        with patch("protectron.client.Transport"):
            agent = ProtectronAgent(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
            )
            assert agent._agent_id == valid_agent_id
            assert agent._environment == "production"
            agent.close()

    def test_start_session(self, agent):
        """Test starting a session."""
        session_id = agent.start_session()
        assert session_id.startswith("sess_")
        assert agent.session_id == session_id

    def test_start_session_custom_id(self, agent):
        """Test starting a session with custom ID."""
        session_id = agent.start_session("sess_custom123456")
        assert session_id == "sess_custom123456"

    def test_end_session(self, agent):
        """Test ending a session."""
        agent.start_session()
        agent.end_session()
        assert agent.session_id is None

    def test_log_action(self, agent):
        """Test logging an action."""
        event_id = agent.log_action(
            "process_refund",
            status="completed",
            details={"amount": 100},
            duration_ms=150,
        )
        assert event_id.startswith("evt_")
        assert agent._buffer.size() == 1

    def test_log_decision(self, agent):
        """Test logging a decision."""
        event_id = agent.log_decision(
            "approve_refund",
            confidence=0.95,
            reasoning="Amount within limits",
            alternatives=["deny", "escalate"],
        )
        assert event_id.startswith("evt_")

    def test_log_tool_call(self, agent):
        """Test logging a tool call."""
        event_id = agent.log_tool_call(
            "search_database",
            input_data={"query": "test"},
            output_data={"results": []},
            duration_ms=50,
            success=True,
        )
        assert event_id.startswith("evt_")

    def test_log_tool_call_failure(self, agent):
        """Test logging a failed tool call."""
        event_id = agent.log_tool_call(
            "search_database",
            success=False,
            error="Connection timeout",
        )
        assert event_id.startswith("evt_")

    def test_log_llm_call(self, agent):
        """Test logging an LLM call."""
        event_id = agent.log_llm_call(
            model="gpt-4",
            provider="openai",
            prompt="Hello",
            response="Hi there!",
            tokens_input=10,
            tokens_output=5,
            duration_ms=1000,
        )
        assert event_id.startswith("evt_")

    def test_log_error(self, agent):
        """Test logging an error."""
        event_id = agent.log_error(
            error_type="ValueError",
            message="Invalid input",
            stack_trace="Traceback...",
        )
        assert event_id.startswith("evt_")

    def test_log_delegation(self, agent):
        """Test logging delegation."""
        event_id = agent.log_delegation(
            to_agent_id="agt_other123456",
            task="Process subtask",
            context={"data": "value"},
        )
        assert event_id.startswith("evt_")

    def test_log_human_override(self, agent):
        """Test logging human override."""
        event_id = agent.log_human_override(
            action="approve_refund",
            original_decision="deny",
            override_decision="approve",
            reviewer="admin@example.com",
            reason="Customer is VIP",
        )
        assert event_id.startswith("evt_")

    def test_trace_context(self, agent):
        """Test trace context manager."""
        with agent.trace("test_operation") as ctx:
            assert ctx.trace_id.startswith("trace_")
            assert ctx.name == "test_operation"

            agent.log_action("inner_action", status="completed")

        assert agent._buffer.size() >= 2

    def test_trace_context_with_error(self, agent):
        """Test trace context with exception."""
        with pytest.raises(ValueError):
            with agent.trace("failing_operation"):
                raise ValueError("Test error")

    def test_check_hitl(self, agent):
        """Test HITL check."""
        result = agent.check_hitl("process_refund", {"amount": 100})
        assert result is False

    def test_is_stopped_active(self, agent):
        """Test is_stopped when agent is active."""
        assert agent.is_stopped() is False

    def test_is_stopped_stopped(self, agent):
        """Test is_stopped when agent is stopped."""
        agent._transport.get_agent_status.return_value = {"lifecycle_status": "stopped"}
        assert agent.is_stopped() is True

    def test_log_when_stopped(self, agent):
        """Test that logging raises when agent is stopped."""
        agent._stopped = True
        with pytest.raises(AgentStoppedError):
            agent.log_action("test", status="completed")

    def test_flush(self, agent):
        """Test flushing events."""
        agent.log_action("action1", status="completed")
        agent.log_action("action2", status="completed")

        flushed = agent.flush()
        assert flushed == 2
        assert agent._buffer.is_empty()

    def test_buffer_stats(self, agent):
        """Test getting buffer stats."""
        agent.log_action("test", status="completed")
        stats = agent.buffer_stats()

        assert "current_size" in stats
        assert stats["current_size"] == 1

    def test_context_manager(self, valid_api_key, valid_agent_id):
        """Test using agent as context manager."""
        with patch("protectron.client.Transport") as MockTransport:
            mock_transport = MagicMock()
            mock_transport.send_batch.return_value = True
            mock_transport.is_closed = False
            MockTransport.return_value = mock_transport

            with ProtectronAgent(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
                flush_interval=1000,
            ) as agent:
                agent.log_action("test", status="completed")

            assert agent._closed is True

    def test_repr(self, agent):
        """Test agent string representation."""
        repr_str = repr(agent)
        assert "ProtectronAgent" in repr_str
        assert agent._agent_id in repr_str

    def test_pii_redaction_enabled(self, valid_api_key, valid_agent_id):
        """Test that PII redaction is enabled by default."""
        with patch("protectron.client.Transport"):
            agent = ProtectronAgent(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
                flush_interval=1000,
            )
            assert agent._pii_redactor is not None
            agent.close()

    def test_pii_redaction_disabled(self, valid_api_key, valid_agent_id):
        """Test disabling PII redaction."""
        with patch("protectron.client.Transport"):
            agent = ProtectronAgent(
                api_key=valid_api_key,
                agent_id=valid_agent_id,
                pii_redaction=False,
                flush_interval=1000,
            )
            assert agent._pii_redactor is None
            agent.close()

    def test_close_idempotent(self, agent):
        """Test that close can be called multiple times."""
        agent.close()
        agent.close()
        assert agent._closed is True
