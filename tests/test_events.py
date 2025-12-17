"""Tests for events module."""

from datetime import datetime, timezone

import pytest

from protectron.events import Event, EventBuilder, EventStatus, EventType


class TestEventType:
    """Tests for EventType enum."""

    def test_event_types_exist(self):
        """Test all required event types exist."""
        assert EventType.AGENT_INVOKED.value == "agent_invoked"
        assert EventType.AGENT_COMPLETED.value == "agent_completed"
        assert EventType.DECISION_MADE.value == "decision"
        assert EventType.TOOL_CALL.value == "tool_call"
        assert EventType.LLM_CALL.value == "llm_call"
        assert EventType.HITL_REQUESTED.value == "hitl_requested"
        assert EventType.ERROR.value == "error"


class TestEventStatus:
    """Tests for EventStatus enum."""

    def test_status_values(self):
        """Test status enum values."""
        assert EventStatus.SUCCESS.value == "success"
        assert EventStatus.FAILURE.value == "failure"
        assert EventStatus.PENDING.value == "pending"
        assert EventStatus.CANCELLED.value == "cancelled"


class TestEvent:
    """Tests for Event dataclass."""

    def test_create_basic_event(self, valid_agent_id):
        """Test creating a basic event."""
        event = Event(
            event_type=EventType.ACTION_COMPLETED,
            agent_id=valid_agent_id,
        )
        assert event.event_type == EventType.ACTION_COMPLETED
        assert event.agent_id == valid_agent_id
        assert event.event_id.startswith("evt_")
        assert event.span_id.startswith("span_")
        assert event.status == EventStatus.SUCCESS

    def test_event_with_all_fields(self, valid_agent_id):
        """Test creating an event with all fields."""
        event = Event(
            event_type=EventType.DECISION_MADE,
            agent_id=valid_agent_id,
            event_name="approve_refund",
            decision="approve",
            confidence=0.95,
            reasoning="Amount within limits",
            alternatives=["deny", "escalate"],
            input_data={"amount": 100},
            output_data={"approved": True},
            duration_ms=150,
        )
        assert event.decision == "approve"
        assert event.confidence == 0.95
        assert event.reasoning == "Amount within limits"
        assert event.alternatives == ["deny", "escalate"]

    def test_invalid_confidence(self, valid_agent_id):
        """Test that invalid confidence raises error."""
        with pytest.raises(ValueError, match="confidence must be"):
            Event(
                event_type=EventType.DECISION_MADE,
                agent_id=valid_agent_id,
                confidence=1.5,
            )

        with pytest.raises(ValueError, match="confidence must be"):
            Event(
                event_type=EventType.DECISION_MADE,
                agent_id=valid_agent_id,
                confidence=-0.1,
            )

    def test_invalid_duration(self, valid_agent_id):
        """Test that negative duration raises error."""
        with pytest.raises(ValueError, match="duration_ms must be"):
            Event(
                event_type=EventType.ACTION_COMPLETED,
                agent_id=valid_agent_id,
                duration_ms=-100,
            )

    def test_to_dict(self, valid_agent_id):
        """Test converting event to dictionary."""
        event = Event(
            event_type=EventType.TOOL_CALL,
            agent_id=valid_agent_id,
            event_name="search_db",
            tool_name="search_db",
            input_data={"query": "test"},
            output_data={"results": []},
            duration_ms=50,
        )
        data = event.to_dict()

        assert data["event_type"] == "tool_call"
        assert data["agent_id"] == valid_agent_id
        assert data["event_name"] == "search_db"
        assert data["attributes"]["gen_ai.tool.name"] == "search_db"
        assert data["context"]["input"] == {"query": "test"}
        assert data["duration_ms"] == 50

    def test_to_json(self, valid_agent_id):
        """Test converting event to JSON."""
        event = Event(
            event_type=EventType.ACTION_COMPLETED,
            agent_id=valid_agent_id,
        )
        json_str = event.to_json()
        assert isinstance(json_str, str)
        assert valid_agent_id in json_str

    def test_from_dict(self, valid_agent_id):
        """Test creating event from dictionary."""
        data = {
            "event_type": "decision",
            "agent_id": valid_agent_id,
            "event_name": "test_decision",
            "status": "success",
            "context": {
                "decision": "approve",
                "confidence": 0.9,
                "reasoning": "Test reason",
            },
            "metadata": {
                "environment": "test",
                "sdk_version": "0.1.0",
            },
        }
        event = Event.from_dict(data)

        assert event.event_type == EventType.DECISION_MADE
        assert event.agent_id == valid_agent_id
        assert event.decision == "approve"
        assert event.confidence == 0.9

    def test_roundtrip(self, valid_agent_id):
        """Test that to_dict and from_dict are reversible."""
        original = Event(
            event_type=EventType.LLM_CALL,
            agent_id=valid_agent_id,
            event_name="gpt-4",
            model="gpt-4",
            provider="openai",
            tokens_input=100,
            tokens_output=50,
            duration_ms=1500,
        )
        data = original.to_dict()
        restored = Event.from_dict(data)

        assert restored.event_type == original.event_type
        assert restored.agent_id == original.agent_id
        assert restored.model == original.model
        assert restored.provider == original.provider
        assert restored.tokens_input == original.tokens_input
        assert restored.tokens_output == original.tokens_output

    def test_error_event(self, valid_agent_id):
        """Test creating an error event."""
        event = Event(
            event_type=EventType.ERROR,
            agent_id=valid_agent_id,
            status=EventStatus.FAILURE,
            error_type="ValueError",
            error_message="Invalid input",
            stack_trace="Traceback...",
        )
        data = event.to_dict()

        assert data["status"] == "failure"
        assert data["error"]["type"] == "ValueError"
        assert data["error"]["message"] == "Invalid input"
        assert data["error"]["stack_trace"] == "Traceback..."


class TestEventBuilder:
    """Tests for EventBuilder class."""

    def test_basic_build(self, valid_agent_id):
        """Test building a basic event."""
        event = (
            EventBuilder(EventType.ACTION_COMPLETED, valid_agent_id)
            .with_name("test_action")
            .build()
        )
        assert event.event_type == EventType.ACTION_COMPLETED
        assert event.event_name == "test_action"

    def test_build_with_trace(self, valid_agent_id):
        """Test building event with trace context."""
        event = (
            EventBuilder(EventType.TOOL_CALL, valid_agent_id)
            .with_trace("trace_abc123", "span_parent")
            .build()
        )
        assert event.trace_id == "trace_abc123"
        assert event.parent_span_id == "span_parent"

    def test_build_with_decision(self, valid_agent_id):
        """Test building event with decision details."""
        event = (
            EventBuilder(EventType.DECISION_MADE, valid_agent_id)
            .with_decision(
                decision="approve",
                confidence=0.95,
                reasoning="Test reason",
                alternatives=["deny"],
            )
            .build()
        )
        assert event.decision == "approve"
        assert event.confidence == 0.95
        assert event.reasoning == "Test reason"
        assert event.alternatives == ["deny"]

    def test_build_with_llm(self, valid_agent_id):
        """Test building event with LLM details."""
        event = (
            EventBuilder(EventType.LLM_CALL, valid_agent_id)
            .with_llm("gpt-4", "openai", tokens_in=100, tokens_out=50)
            .build()
        )
        assert event.model == "gpt-4"
        assert event.provider == "openai"
        assert event.tokens_input == 100
        assert event.tokens_output == 50

    def test_build_with_error(self, valid_agent_id):
        """Test building event with error details."""
        event = (
            EventBuilder(EventType.ERROR, valid_agent_id)
            .with_error("ValueError", "Test error", "Stack trace...")
            .build()
        )
        assert event.status == EventStatus.FAILURE
        assert event.error_type == "ValueError"
        assert event.error_message == "Test error"
        assert event.stack_trace == "Stack trace..."

    def test_build_with_metadata(self, valid_agent_id):
        """Test building event with metadata."""
        event = (
            EventBuilder(EventType.ACTION_COMPLETED, valid_agent_id)
            .with_metadata(custom_field="value", another="data")
            .build()
        )
        assert event.metadata["custom_field"] == "value"
        assert event.metadata["another"] == "data"

    def test_fluent_chaining(self, valid_agent_id):
        """Test fluent builder chaining."""
        event = (
            EventBuilder(EventType.TOOL_CALL, valid_agent_id)
            .with_name("search")
            .with_tool("search_db")
            .with_input({"query": "test"})
            .with_output({"results": []})
            .with_duration(100)
            .with_session("sess_abc")
            .with_metadata(source="test")
            .build()
        )
        assert event.event_name == "search"
        assert event.tool_name == "search_db"
        assert event.input_data == {"query": "test"}
        assert event.output_data == {"results": []}
        assert event.duration_ms == 100
        assert event.session_id == "sess_abc"
