"""Tests for decorators module."""

from unittest.mock import MagicMock, patch

import pytest

from protectron.decorators import (
    _safe_repr,
    log_action,
    log_decision,
    log_tool,
    require_hitl,
    trace,
)


@pytest.fixture
def mock_agent():
    """Create a mock ProtectronAgent."""
    agent = MagicMock()
    agent._agent_id = "agt_test123456789"
    agent.log_action.return_value = "evt_action123"
    agent.log_tool_call.return_value = "evt_tool123"
    agent.log_decision.return_value = "evt_decision123"
    agent.log_error.return_value = "evt_error123"
    agent.check_hitl.return_value = False
    
    # Create a proper context manager for trace
    trace_ctx = MagicMock()
    trace_ctx.trace_id = "trace_test123"
    agent.trace.return_value.__enter__ = MagicMock(return_value=trace_ctx)
    agent.trace.return_value.__exit__ = MagicMock(return_value=False)
    
    return agent


class TestTraceDecorator:
    """Tests for @trace decorator."""

    def test_trace_basic(self, mock_agent):
        """Test basic trace decorator."""
        @trace(mock_agent, "test_operation")
        def my_function():
            return "result"

        result = my_function()
        
        assert result == "result"
        mock_agent.trace.assert_called_once_with("test_operation", metadata=None)

    def test_trace_default_name(self, mock_agent):
        """Test trace uses function name by default."""
        @trace(mock_agent)
        def my_custom_function():
            return "result"

        my_custom_function()
        mock_agent.trace.assert_called_once_with("my_custom_function", metadata=None)

    def test_trace_with_metadata(self, mock_agent):
        """Test trace with metadata."""
        @trace(mock_agent, "test_op", metadata={"key": "value"})
        def my_function():
            return "result"

        my_function()
        mock_agent.trace.assert_called_once_with("test_op", metadata={"key": "value"})


class TestLogActionDecorator:
    """Tests for @log_action decorator."""

    def test_log_action_basic(self, mock_agent):
        """Test basic log_action decorator."""
        @log_action(mock_agent, "my_action")
        def my_function():
            return "result"

        result = my_function()
        
        assert result == "result"
        mock_agent.log_action.assert_called_once()
        call_kwargs = mock_agent.log_action.call_args[1]
        assert call_kwargs["action"] == "my_action"
        assert call_kwargs["status"] == "completed"

    def test_log_action_with_args(self, mock_agent):
        """Test log_action with log_args=True."""
        @log_action(mock_agent, "my_action", log_args=True)
        def my_function(x, y):
            return x + y

        result = my_function(1, 2)
        
        assert result == 3
        call_kwargs = mock_agent.log_action.call_args[1]
        assert "args" in call_kwargs["details"]

    def test_log_action_with_result(self, mock_agent):
        """Test log_action with log_result=True."""
        @log_action(mock_agent, "my_action", log_result=True)
        def my_function():
            return {"status": "done"}

        my_function()
        
        call_kwargs = mock_agent.log_action.call_args[1]
        assert "result" in call_kwargs["details"]

    def test_log_action_on_error(self, mock_agent):
        """Test log_action logs errors."""
        @log_action(mock_agent, "failing_action")
        def my_function():
            raise ValueError("Test error")

        with pytest.raises(ValueError):
            my_function()

        # Should log action as failed
        action_call = mock_agent.log_action.call_args[1]
        assert action_call["status"] == "failed"
        
        # Should also log error
        mock_agent.log_error.assert_called_once()


class TestLogToolDecorator:
    """Tests for @log_tool decorator."""

    def test_log_tool_basic(self, mock_agent):
        """Test basic log_tool decorator."""
        @log_tool(mock_agent, "search_db")
        def search(query):
            return [{"id": 1}]

        result = search("test")
        
        assert result == [{"id": 1}]
        mock_agent.log_tool_call.assert_called_once()
        call_kwargs = mock_agent.log_tool_call.call_args[1]
        assert call_kwargs["tool_name"] == "search_db"
        assert call_kwargs["success"] is True

    def test_log_tool_no_input(self, mock_agent):
        """Test log_tool with log_input=False."""
        @log_tool(mock_agent, "search_db", log_input=False)
        def search(query):
            return [{"id": 1}]

        search("test")
        
        call_kwargs = mock_agent.log_tool_call.call_args[1]
        assert call_kwargs["input_data"] is None

    def test_log_tool_no_output(self, mock_agent):
        """Test log_tool with log_output=False."""
        @log_tool(mock_agent, "search_db", log_output=False)
        def search(query):
            return [{"id": 1}]

        search("test")
        
        call_kwargs = mock_agent.log_tool_call.call_args[1]
        assert call_kwargs["output_data"] is None

    def test_log_tool_on_error(self, mock_agent):
        """Test log_tool logs errors."""
        @log_tool(mock_agent, "failing_tool")
        def my_tool():
            raise RuntimeError("Tool failed")

        with pytest.raises(RuntimeError):
            my_tool()

        call_kwargs = mock_agent.log_tool_call.call_args[1]
        assert call_kwargs["success"] is False
        assert "Tool failed" in call_kwargs["error"]


class TestLogDecisionDecorator:
    """Tests for @log_decision decorator."""

    def test_log_decision_basic(self, mock_agent):
        """Test basic log_decision decorator."""
        @log_decision(mock_agent, "approve_request")
        def decide():
            return "approved"

        result = decide()
        
        assert result == "approved"
        mock_agent.log_decision.assert_called_once()

    def test_log_decision_with_dict_result(self, mock_agent):
        """Test log_decision with dict result."""
        @log_decision(mock_agent, "evaluate")
        def evaluate():
            return {
                "decision": "approve",
                "confidence": 0.95,
                "reasoning": "Good score",
            }

        evaluate()
        
        call_kwargs = mock_agent.log_decision.call_args[1]
        assert call_kwargs["decision"] == "approve"
        assert call_kwargs["confidence"] == 0.95
        assert call_kwargs["reasoning"] == "Good score"

    def test_log_decision_with_extractors(self, mock_agent):
        """Test log_decision with custom extractors."""
        @log_decision(
            mock_agent,
            "custom_decision",
            confidence_extractor=lambda r: r["score"],
            reasoning_extractor=lambda r: r["reason"],
        )
        def decide():
            return {"score": 0.8, "reason": "Custom reason"}

        decide()
        
        call_kwargs = mock_agent.log_decision.call_args[1]
        assert call_kwargs["confidence"] == 0.8
        assert call_kwargs["reasoning"] == "Custom reason"


class TestRequireHitlDecorator:
    """Tests for @require_hitl decorator."""

    def test_require_hitl_not_required(self, mock_agent):
        """Test when HITL is not required."""
        mock_agent.check_hitl.return_value = False

        @require_hitl(mock_agent, "delete_item")
        def delete_item(item_id):
            return {"deleted": item_id}

        result = delete_item("123")
        
        assert result == {"deleted": "123"}
        mock_agent.check_hitl.assert_called_once()
        mock_agent.request_approval.assert_not_called()

    def test_require_hitl_approved(self, mock_agent):
        """Test when HITL is required and approved."""
        mock_agent.check_hitl.return_value = True
        mock_agent.request_approval.return_value = MagicMock(approved=True)

        @require_hitl(mock_agent, "delete_item")
        def delete_item(item_id):
            return {"deleted": item_id}

        result = delete_item("123")
        
        assert result == {"deleted": "123"}
        mock_agent.request_approval.assert_called_once()

    def test_require_hitl_rejected(self, mock_agent):
        """Test when HITL is required and rejected."""
        mock_agent.check_hitl.return_value = True
        mock_agent.request_approval.return_value = MagicMock(
            approved=False, reason="Not allowed"
        )

        @require_hitl(mock_agent, "delete_item")
        def delete_item(item_id):
            return {"deleted": item_id}

        with pytest.raises(PermissionError, match="HITL approval rejected"):
            delete_item("123")

    def test_require_hitl_with_on_reject(self, mock_agent):
        """Test require_hitl with custom on_reject handler."""
        mock_agent.check_hitl.return_value = True
        mock_agent.request_approval.return_value = MagicMock(
            approved=False, reason="Not allowed"
        )

        def handle_rejection(item_id):
            return {"status": "rejected", "item_id": item_id}

        @require_hitl(mock_agent, "delete_item", on_reject=handle_rejection)
        def delete_item(item_id):
            return {"deleted": item_id}

        result = delete_item("123")
        
        assert result == {"status": "rejected", "item_id": "123"}


class TestSafeRepr:
    """Tests for _safe_repr helper."""

    def test_safe_repr_primitives(self):
        """Test safe_repr with primitive types."""
        assert _safe_repr(None) is None
        assert _safe_repr("hello") == "hello"
        assert _safe_repr(42) == 42
        assert _safe_repr(3.14) == 3.14
        assert _safe_repr(True) is True

    def test_safe_repr_list(self):
        """Test safe_repr with list."""
        result = _safe_repr([1, 2, 3])
        assert result == [1, 2, 3]

    def test_safe_repr_dict(self):
        """Test safe_repr with dict."""
        result = _safe_repr({"a": 1, "b": 2})
        assert result == {"a": 1, "b": 2}

    def test_safe_repr_truncates_long_strings(self):
        """Test safe_repr truncates long strings."""
        long_string = "x" * 1000
        result = _safe_repr(long_string, max_length=100)
        assert len(result) == 103  # 100 + "..."
        assert result.endswith("...")

    def test_safe_repr_handles_unserializable(self):
        """Test safe_repr handles unserializable objects."""
        class Unserializable:
            def __repr__(self):
                raise Exception("Cannot repr")

        result = _safe_repr(Unserializable())
        assert result == "<unserializable>"
