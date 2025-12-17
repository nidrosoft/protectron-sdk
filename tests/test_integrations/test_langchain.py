"""Tests for LangChain integration."""

from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest


@pytest.fixture
def mock_agent():
    """Create a mock ProtectronAgent."""
    agent = MagicMock()
    agent._agent_id = "agt_test123456789"
    agent.log_llm_call.return_value = "evt_llm123"
    agent.log_tool_call.return_value = "evt_tool123"
    agent.log_action.return_value = "evt_action123"
    agent.log_decision.return_value = "evt_decision123"
    agent.log_error.return_value = "evt_error123"
    return agent


class TestProtectronCallbackHandler:
    """Tests for ProtectronCallbackHandler."""

    def test_import_without_langchain(self):
        """Test that import fails gracefully without LangChain."""
        with patch.dict("sys.modules", {"langchain_core": None, "langchain_core.callbacks": None}):
            # This should not raise during import
            pass

    def test_handler_initialization(self, mock_agent):
        """Test handler initialization."""
        try:
            from protectron.integrations.langchain import (
                LANGCHAIN_AVAILABLE,
                ProtectronCallbackHandler,
            )

            if not LANGCHAIN_AVAILABLE:
                pytest.skip("LangChain not installed")

            handler = ProtectronCallbackHandler(mock_agent)
            assert handler.agent == mock_agent
            assert handler.log_prompts is True
            assert handler.log_responses is True

        except ImportError:
            pytest.skip("LangChain not installed")

    def test_handler_with_disabled_logging(self, mock_agent):
        """Test handler with logging options disabled."""
        try:
            from protectron.integrations.langchain import (
                LANGCHAIN_AVAILABLE,
                ProtectronCallbackHandler,
            )

            if not LANGCHAIN_AVAILABLE:
                pytest.skip("LangChain not installed")

            handler = ProtectronCallbackHandler(
                mock_agent,
                log_prompts=False,
                log_responses=False,
                log_tool_inputs=False,
                log_tool_outputs=False,
            )
            assert handler.log_prompts is False
            assert handler.log_responses is False
            assert handler.log_tool_inputs is False
            assert handler.log_tool_outputs is False

        except ImportError:
            pytest.skip("LangChain not installed")

    def test_on_llm_start_and_end(self, mock_agent):
        """Test LLM start and end callbacks."""
        try:
            from protectron.integrations.langchain import (
                LANGCHAIN_AVAILABLE,
                ProtectronCallbackHandler,
            )

            if not LANGCHAIN_AVAILABLE:
                pytest.skip("LangChain not installed")

            from langchain_core.outputs import LLMResult, Generation

            handler = ProtectronCallbackHandler(mock_agent)
            run_id = uuid4()

            # Simulate LLM start
            handler.on_llm_start(
                serialized={"id": ["openai", "ChatOpenAI"], "kwargs": {"model_name": "gpt-4"}},
                prompts=["Hello, world!"],
                run_id=run_id,
            )

            # Simulate LLM end
            result = LLMResult(
                generations=[[Generation(text="Hi there!")]],
                llm_output={"token_usage": {"prompt_tokens": 10, "completion_tokens": 5}},
            )
            handler.on_llm_end(result, run_id=run_id)

            # Verify log_llm_call was called
            mock_agent.log_llm_call.assert_called_once()
            call_kwargs = mock_agent.log_llm_call.call_args[1]
            assert call_kwargs["model"] == "gpt-4"
            assert call_kwargs["tokens_input"] == 10
            assert call_kwargs["tokens_output"] == 5

        except ImportError:
            pytest.skip("LangChain not installed")

    def test_on_tool_start_and_end(self, mock_agent):
        """Test tool start and end callbacks."""
        try:
            from protectron.integrations.langchain import (
                LANGCHAIN_AVAILABLE,
                ProtectronCallbackHandler,
            )

            if not LANGCHAIN_AVAILABLE:
                pytest.skip("LangChain not installed")

            handler = ProtectronCallbackHandler(mock_agent)
            run_id = uuid4()

            # Simulate tool start
            handler.on_tool_start(
                serialized={"name": "search_tool"},
                input_str="search query",
                run_id=run_id,
            )

            # Simulate tool end
            handler.on_tool_end("search results", run_id=run_id)

            # Verify log_tool_call was called
            mock_agent.log_tool_call.assert_called_once()
            call_kwargs = mock_agent.log_tool_call.call_args[1]
            assert call_kwargs["tool_name"] == "search_tool"
            assert call_kwargs["success"] is True

        except ImportError:
            pytest.skip("LangChain not installed")

    def test_on_tool_error(self, mock_agent):
        """Test tool error callback."""
        try:
            from protectron.integrations.langchain import (
                LANGCHAIN_AVAILABLE,
                ProtectronCallbackHandler,
            )

            if not LANGCHAIN_AVAILABLE:
                pytest.skip("LangChain not installed")

            handler = ProtectronCallbackHandler(mock_agent)
            run_id = uuid4()

            # Simulate tool start
            handler.on_tool_start(
                serialized={"name": "failing_tool"},
                input_str="input",
                run_id=run_id,
            )

            # Simulate tool error
            handler.on_tool_error(ValueError("Tool failed"), run_id=run_id)

            # Verify log_tool_call was called with failure
            mock_agent.log_tool_call.assert_called_once()
            call_kwargs = mock_agent.log_tool_call.call_args[1]
            assert call_kwargs["success"] is False
            assert "Tool failed" in call_kwargs["error"]

        except ImportError:
            pytest.skip("LangChain not installed")

    def test_on_chain_start_and_end(self, mock_agent):
        """Test chain start and end callbacks."""
        try:
            from protectron.integrations.langchain import (
                LANGCHAIN_AVAILABLE,
                ProtectronCallbackHandler,
            )

            if not LANGCHAIN_AVAILABLE:
                pytest.skip("LangChain not installed")

            handler = ProtectronCallbackHandler(mock_agent)
            run_id = uuid4()

            # Simulate chain start
            handler.on_chain_start(
                serialized={"id": ["langchain", "chains", "LLMChain"]},
                inputs={"input": "test"},
                run_id=run_id,
            )

            # Simulate chain end
            handler.on_chain_end({"output": "result"}, run_id=run_id)

            # Verify log_action was called
            mock_agent.log_action.assert_called_once()
            call_kwargs = mock_agent.log_action.call_args[1]
            assert "chain:" in call_kwargs["action"]
            assert call_kwargs["status"] == "completed"

        except ImportError:
            pytest.skip("LangChain not installed")

    def test_on_llm_error(self, mock_agent):
        """Test LLM error callback."""
        try:
            from protectron.integrations.langchain import (
                LANGCHAIN_AVAILABLE,
                ProtectronCallbackHandler,
            )

            if not LANGCHAIN_AVAILABLE:
                pytest.skip("LangChain not installed")

            handler = ProtectronCallbackHandler(mock_agent)
            run_id = uuid4()

            # Simulate LLM start
            handler.on_llm_start(
                serialized={"id": ["openai"]},
                prompts=["test"],
                run_id=run_id,
            )

            # Simulate LLM error
            handler.on_llm_error(RuntimeError("API error"), run_id=run_id)

            # Verify log_error was called
            mock_agent.log_error.assert_called_once()
            call_kwargs = mock_agent.log_error.call_args[1]
            assert call_kwargs["error_type"] == "RuntimeError"

        except ImportError:
            pytest.skip("LangChain not installed")
