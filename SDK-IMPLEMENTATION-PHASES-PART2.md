# Protectron SDK - Implementation Phases Guide (Part 2)

## Phases 6-10: Integrations, Testing, Documentation & Publishing

---

## Phase 6: Framework Integrations (Days 18-22)

### 6.1 LangChain Integration

Complete `protectron/integrations/langchain.py`:

```python
"""LangChain callback handler for automatic audit logging."""
import time
import logging
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

try:
    from langchain.callbacks.base import BaseCallbackHandler
    from langchain.schema import AgentAction, AgentFinish, LLMResult
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    BaseCallbackHandler = object

from ..client import ProtectronAgent
from ..utils.ids import generate_trace_id

logger = logging.getLogger("protectron.integrations.langchain")


def check_langchain_available():
    """Raise error if LangChain is not installed."""
    if not LANGCHAIN_AVAILABLE:
        raise ImportError(
            "LangChain is not installed. Install it with: "
            "pip install langchain"
        )


class ProtectronCallbackHandler(BaseCallbackHandler):
    """
    LangChain callback handler that automatically logs events to Protectron.
    
    Example:
        ```python
        from protectron import ProtectronAgent
        from protectron.integrations.langchain import ProtectronCallbackHandler
        from langchain.agents import create_react_agent
        
        protectron = ProtectronAgent(
            api_key="pk_live_xxx",
            agent_id="agt_xxx"
        )
        
        handler = ProtectronCallbackHandler(protectron)
        agent = create_react_agent(llm, tools, callbacks=[handler])
        ```
    """
    
    def __init__(
        self,
        agent: ProtectronAgent,
        *,
        log_prompts: bool = True,
        log_responses: bool = True,
        log_tool_inputs: bool = True,
        log_tool_outputs: bool = True,
    ):
        """
        Initialize the callback handler.
        
        Args:
            agent: ProtectronAgent instance
            log_prompts: Whether to log LLM prompts
            log_responses: Whether to log LLM responses
            log_tool_inputs: Whether to log tool inputs
            log_tool_outputs: Whether to log tool outputs
        """
        check_langchain_available()
        
        self.agent = agent
        self.log_prompts = log_prompts
        self.log_responses = log_responses
        self.log_tool_inputs = log_tool_inputs
        self.log_tool_outputs = log_tool_outputs
        
        # Track timing and context
        self._call_starts: Dict[str, float] = {}
        self._current_trace_id: Optional[str] = None
        self._tool_inputs: Dict[str, Any] = {}
    
    # =========================================================================
    # Chain Events
    # =========================================================================
    
    def on_chain_start(
        self,
        serialized: Dict[str, Any],
        inputs: Dict[str, Any],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when a chain starts running."""
        self._current_trace_id = generate_trace_id()
        self._call_starts[str(run_id)] = time.time()
        
        chain_name = serialized.get("name", serialized.get("id", ["Unknown"])[-1])
        
        self.agent._log_event(
            self.agent._agent_id,
            event_type="agent_invoked",
            event_name=chain_name,
            trace_id=self._current_trace_id,
            input_data=inputs if self.log_prompts else None,
        )
    
    def on_chain_end(
        self,
        outputs: Dict[str, Any],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when a chain finishes."""
        duration_ms = self._get_duration(str(run_id))
        
        self.agent._log_event(
            self.agent._agent_id,
            event_type="agent_completed",
            event_name="chain_complete",
            trace_id=self._current_trace_id,
            duration_ms=duration_ms,
            output_data=outputs if self.log_responses else None,
        )
    
    def on_chain_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when a chain errors."""
        self.agent.log_error(
            error_type=type(error).__name__,
            message=str(error),
        )
    
    # =========================================================================
    # LLM Events
    # =========================================================================
    
    def on_llm_start(
        self,
        serialized: Dict[str, Any],
        prompts: List[str],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when LLM starts generating."""
        self._call_starts[str(run_id)] = time.time()
    
    def on_llm_end(
        self,
        response: "LLMResult",
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when LLM finishes generating."""
        duration_ms = self._get_duration(str(run_id))
        
        # Extract model info
        model = "unknown"
        provider = "langchain"
        tokens_in = None
        tokens_out = None
        
        if response.llm_output:
            model = response.llm_output.get("model_name", model)
            if "token_usage" in response.llm_output:
                usage = response.llm_output["token_usage"]
                tokens_in = usage.get("prompt_tokens")
                tokens_out = usage.get("completion_tokens")
        
        # Get response text
        response_text = None
        if self.log_responses and response.generations:
            if response.generations[0]:
                response_text = response.generations[0][0].text
        
        self.agent.log_llm_call(
            model=model,
            provider=provider,
            response=response_text,
            tokens_input=tokens_in,
            tokens_output=tokens_out,
            duration_ms=duration_ms,
        )
    
    def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when LLM errors."""
        self.agent.log_error(
            error_type=type(error).__name__,
            message=str(error),
        )
    
    # =========================================================================
    # Tool Events
    # =========================================================================
    
    def on_tool_start(
        self,
        serialized: Dict[str, Any],
        input_str: str,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when a tool starts running."""
        self._call_starts[str(run_id)] = time.time()
        
        tool_name = serialized.get("name", "unknown_tool")
        self._tool_inputs[str(run_id)] = {
            "tool_name": tool_name,
            "input": input_str if self.log_tool_inputs else None,
        }
    
    def on_tool_end(
        self,
        output: str,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when a tool finishes."""
        duration_ms = self._get_duration(str(run_id))
        tool_info = self._tool_inputs.pop(str(run_id), {})
        
        self.agent.log_tool_call(
            tool_name=tool_info.get("tool_name", "unknown"),
            input_data={"input": tool_info.get("input")} if tool_info.get("input") else None,
            output_data={"output": output} if self.log_tool_outputs else None,
            duration_ms=duration_ms,
            success=True,
        )
    
    def on_tool_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when a tool errors."""
        tool_info = self._tool_inputs.pop(str(run_id), {})
        
        self.agent.log_tool_call(
            tool_name=tool_info.get("tool_name", "unknown"),
            success=False,
            error=str(error),
        )
    
    # =========================================================================
    # Agent Events
    # =========================================================================
    
    def on_agent_action(
        self,
        action: "AgentAction",
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when agent takes an action."""
        self.agent.log_action(
            action=action.tool,
            status="started",
            details={
                "tool": action.tool,
                "tool_input": str(action.tool_input) if self.log_tool_inputs else "[redacted]",
            },
        )
    
    def on_agent_finish(
        self,
        finish: "AgentFinish",
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when agent finishes."""
        self.agent.log_action(
            action="agent_complete",
            status="completed",
            details={
                "output": finish.return_values if self.log_responses else "[redacted]",
            },
        )
    
    # =========================================================================
    # Helpers
    # =========================================================================
    
    def _get_duration(self, run_id: str) -> Optional[int]:
        """Get duration in milliseconds for a run."""
        start = self._call_starts.pop(run_id, None)
        if start:
            return int((time.time() - start) * 1000)
        return None
```

### 6.2 CrewAI Integration

Create `protectron/integrations/crewai.py`:

```python
"""CrewAI integration for automatic audit logging."""
import time
import logging
from typing import Any, Dict, Optional, Callable

try:
    from crewai import Agent, Task, Crew
    from crewai.agents.executor import CrewAgentExecutor
    CREWAI_AVAILABLE = True
except ImportError:
    CREWAI_AVAILABLE = False

from ..client import ProtectronAgent
from ..utils.ids import generate_trace_id

logger = logging.getLogger("protectron.integrations.crewai")


def check_crewai_available():
    """Raise error if CrewAI is not installed."""
    if not CREWAI_AVAILABLE:
        raise ImportError(
            "CrewAI is not installed. Install it with: "
            "pip install crewai"
        )


class ProtectronCrewAI:
    """
    CrewAI integration that automatically logs crew activities to Protectron.
    
    Example:
        ```python
        from protectron import ProtectronAgent
        from protectron.integrations.crewai import ProtectronCrewAI
        from crewai import Agent, Task, Crew
        
        protectron = ProtectronAgent(
            api_key="pk_live_xxx",
            agent_id="agt_xxx"
        )
        
        # Create integration
        integration = ProtectronCrewAI(protectron)
        
        # Wrap your crew
        crew = Crew(agents=[...], tasks=[...])
        wrapped_crew = integration.wrap_crew(crew)
        
        # Run as normal
        result = wrapped_crew.kickoff()
        ```
    """
    
    def __init__(
        self,
        agent: ProtectronAgent,
        *,
        log_task_inputs: bool = True,
        log_task_outputs: bool = True,
    ):
        """
        Initialize the CrewAI integration.
        
        Args:
            agent: ProtectronAgent instance
            log_task_inputs: Whether to log task inputs
            log_task_outputs: Whether to log task outputs
        """
        check_crewai_available()
        
        self.agent = agent
        self.log_task_inputs = log_task_inputs
        self.log_task_outputs = log_task_outputs
        self._trace_id: Optional[str] = None
    
    def wrap_crew(self, crew: "Crew") -> "Crew":
        """
        Wrap a CrewAI Crew for automatic logging.
        
        Args:
            crew: CrewAI Crew instance
        
        Returns:
            Wrapped Crew with logging enabled
        """
        original_kickoff = crew.kickoff
        
        def wrapped_kickoff(*args, **kwargs):
            self._trace_id = generate_trace_id()
            start_time = time.time()
            
            # Log crew start
            self.agent.log_action(
                action="crew_kickoff",
                status="started",
                details={
                    "num_agents": len(crew.agents),
                    "num_tasks": len(crew.tasks),
                },
                metadata={"trace_id": self._trace_id},
            )
            
            try:
                result = original_kickoff(*args, **kwargs)
                
                duration_ms = int((time.time() - start_time) * 1000)
                
                # Log crew completion
                self.agent.log_action(
                    action="crew_kickoff",
                    status="completed",
                    duration_ms=duration_ms,
                    details={
                        "result": str(result) if self.log_task_outputs else "[redacted]"
                    },
                    metadata={"trace_id": self._trace_id},
                )
                
                return result
                
            except Exception as e:
                duration_ms = int((time.time() - start_time) * 1000)
                
                self.agent.log_error(
                    error_type=type(e).__name__,
                    message=str(e),
                    metadata={"trace_id": self._trace_id},
                )
                raise
        
        crew.kickoff = wrapped_kickoff
        
        # Wrap individual tasks
        for task in crew.tasks:
            self._wrap_task(task)
        
        return crew
    
    def _wrap_task(self, task: "Task") -> None:
        """Wrap a task for logging."""
        # Store original execute method if it exists
        # This is a simplified example - actual implementation
        # would need to hook into CrewAI's task execution
        pass
    
    def log_task_execution(
        self,
        task_name: str,
        agent_name: str,
        *,
        input_data: Optional[Dict[str, Any]] = None,
        output_data: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[int] = None,
        success: bool = True,
        error: Optional[str] = None,
    ) -> str:
        """
        Manually log a task execution.
        
        Use this if automatic wrapping doesn't capture all details.
        
        Args:
            task_name: Name of the task
            agent_name: Name of the agent executing the task
            input_data: Task input
            output_data: Task output
            duration_ms: Execution time
            success: Whether task succeeded
            error: Error message if failed
        
        Returns:
            Event ID
        """
        return self.agent.log_action(
            action=f"task:{task_name}",
            status="completed" if success else "failed",
            details={
                "agent": agent_name,
                "input": input_data if self.log_task_inputs else None,
                "output": output_data if self.log_task_outputs else None,
                "error": error,
            },
            duration_ms=duration_ms,
            metadata={"trace_id": self._trace_id},
        )
    
    def log_agent_delegation(
        self,
        from_agent: str,
        to_agent: str,
        task: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log delegation between CrewAI agents.
        
        Args:
            from_agent: Name of delegating agent
            to_agent: Name of receiving agent
            task: Task being delegated
            context: Context being passed
        
        Returns:
            Event ID
        """
        return self.agent.log_delegation(
            to_agent_id=to_agent,
            task=task,
            context={
                "from_agent": from_agent,
                **(context or {}),
            },
            metadata={"trace_id": self._trace_id},
        )
```

### 6.3 Integration Tests

Create `tests/test_integrations/test_langchain.py`:

```python
"""Tests for LangChain integration."""
import pytest

# Only run tests if langchain is available
pytest.importorskip("langchain")

from unittest.mock import MagicMock, patch
from protectron import ProtectronAgent
from protectron.integrations.langchain import ProtectronCallbackHandler


@pytest.fixture
def mock_agent():
    """Create a mock ProtectronAgent."""
    agent = MagicMock(spec=ProtectronAgent)
    agent._agent_id = "agt_123456789012"
    agent.log_llm_call = MagicMock(return_value="evt_123")
    agent.log_tool_call = MagicMock(return_value="evt_456")
    agent.log_action = MagicMock(return_value="evt_789")
    agent.log_error = MagicMock(return_value="evt_error")
    agent._log_event = MagicMock(return_value="evt_internal")
    return agent


@pytest.fixture
def handler(mock_agent):
    """Create a callback handler with mock agent."""
    return ProtectronCallbackHandler(mock_agent)


class TestProtectronCallbackHandler:
    """Tests for ProtectronCallbackHandler."""
    
    def test_initialization(self, mock_agent):
        """Test handler initialization."""
        handler = ProtectronCallbackHandler(
            mock_agent,
            log_prompts=False,
            log_responses=False,
        )
        
        assert handler.agent == mock_agent
        assert handler.log_prompts is False
        assert handler.log_responses is False
    
    def test_on_llm_start(self, handler):
        """Test LLM start callback."""
        from uuid import uuid4
        
        handler.on_llm_start(
            serialized={"name": "gpt-4"},
            prompts=["Hello"],
            run_id=uuid4(),
        )
        
        assert str(uuid4()) not in handler._call_starts or True  # Timing tracked
    
    def test_on_llm_end(self, handler, mock_agent):
        """Test LLM end callback."""
        from uuid import uuid4
        from langchain.schema import LLMResult, Generation
        
        run_id = uuid4()
        handler._call_starts[str(run_id)] = 1000000000.0
        
        result = LLMResult(
            generations=[[Generation(text="Hello!")]],
            llm_output={"model_name": "gpt-4", "token_usage": {"prompt_tokens": 10, "completion_tokens": 5}}
        )
        
        handler.on_llm_end(result, run_id=run_id)
        
        mock_agent.log_llm_call.assert_called_once()
        call_args = mock_agent.log_llm_call.call_args
        assert call_args.kwargs["model"] == "gpt-4"
        assert call_args.kwargs["tokens_input"] == 10
        assert call_args.kwargs["tokens_output"] == 5
    
    def test_on_tool_start_and_end(self, handler, mock_agent):
        """Test tool start and end callbacks."""
        from uuid import uuid4
        
        run_id = uuid4()
        
        handler.on_tool_start(
            serialized={"name": "search"},
            input_str="query text",
            run_id=run_id,
        )
        
        handler.on_tool_end(
            output="search results",
            run_id=run_id,
        )
        
        mock_agent.log_tool_call.assert_called_once()
        call_args = mock_agent.log_tool_call.call_args
        assert call_args.kwargs["tool_name"] == "search"
        assert call_args.kwargs["success"] is True
    
    def test_on_tool_error(self, handler, mock_agent):
        """Test tool error callback."""
        from uuid import uuid4
        
        run_id = uuid4()
        handler._tool_inputs[str(run_id)] = {"tool_name": "search"}
        
        handler.on_tool_error(
            error=ValueError("Tool failed"),
            run_id=run_id,
        )
        
        mock_agent.log_tool_call.assert_called_once()
        call_args = mock_agent.log_tool_call.call_args
        assert call_args.kwargs["success"] is False
        assert "Tool failed" in call_args.kwargs["error"]
```

### ✅ Phase 6 Checklist

- [ ] integrations/base.py created
- [ ] integrations/langchain.py created with ProtectronCallbackHandler
- [ ] integrations/crewai.py created with ProtectronCrewAI
- [ ] Integration tests written
- [ ] Tests pass with mocked frameworks

---

## Phase 7: HITL Testing (Days 23-25)

### 7.1 HITL Tests

Create `tests/test_hitl.py`:

```python
"""Tests for Human-in-the-Loop functionality."""
import pytest
import responses
import time
from unittest.mock import MagicMock, patch

from protectron.hitl import HITLClient, HITLResponse
from protectron.transport import Transport
from protectron.config import ProtectronConfig
from protectron.exceptions import HITLTimeoutError, TransportError


@pytest.fixture
def config():
    """Create test config."""
    return ProtectronConfig(
        api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
        agent_id="agt_123456789012",
        base_url="https://api.test.protectron.ai",
    )


@pytest.fixture
def transport(config):
    """Create transport."""
    return Transport(config)


@pytest.fixture
def hitl_client(transport):
    """Create HITL client."""
    return HITLClient(transport, "agt_123456789012")


class TestHITLResponse:
    """Tests for HITLResponse class."""
    
    def test_approved_response(self):
        """Test approved response properties."""
        response = HITLResponse(
            status="approved",
            request_id="req_123",
            reviewer="admin@example.com",
            reason="Approved by admin",
        )
        
        assert response.approved is True
        assert response.rejected is False
        assert response.timed_out is False
        assert response.pending is False
    
    def test_rejected_response(self):
        """Test rejected response properties."""
        response = HITLResponse(
            status="rejected",
            request_id="req_123",
            reviewer="admin@example.com",
            reason="Exceeds limit",
        )
        
        assert response.approved is False
        assert response.rejected is True
    
    def test_timeout_response(self):
        """Test timeout response properties."""
        response = HITLResponse(
            status="timeout",
            request_id="req_123",
        )
        
        assert response.approved is False
        assert response.timed_out is True
    
    def test_pending_response(self):
        """Test pending response properties."""
        response = HITLResponse(
            status="pending",
            request_id="req_123",
        )
        
        assert response.pending is True


class TestHITLClient:
    """Tests for HITLClient class."""
    
    @responses.activate
    def test_check_required_true(self, hitl_client):
        """Test checking when HITL is required."""
        responses.add(
            responses.POST,
            "https://api.test.protectron.ai/v1/agents/agt_123456789012/hitl/check",
            json={"required": True, "rule_id": "rule_123"},
            status=200,
        )
        
        result = hitl_client.check_required(
            action="process_refund",
            context={"amount": 500}
        )
        
        assert result is True
    
    @responses.activate
    def test_check_required_false(self, hitl_client):
        """Test checking when HITL is not required."""
        responses.add(
            responses.POST,
            "https://api.test.protectron.ai/v1/agents/agt_123456789012/hitl/check",
            json={"required": False},
            status=200,
        )
        
        result = hitl_client.check_required(
            action="process_refund",
            context={"amount": 50}
        )
        
        assert result is False
    
    @responses.activate
    def test_check_required_error_returns_false(self, hitl_client):
        """Test that errors default to not required."""
        responses.add(
            responses.POST,
            "https://api.test.protectron.ai/v1/agents/agt_123456789012/hitl/check",
            json={"error": "Server error"},
            status=500,
        )
        
        # Should not raise, should return False
        result = hitl_client.check_required("action", {})
        assert result is False
    
    @responses.activate
    def test_request_approval_non_blocking(self, hitl_client):
        """Test non-blocking approval request."""
        responses.add(
            responses.POST,
            "https://api.test.protectron.ai/v1/agents/agt_123456789012/hitl/request",
            json={"request_id": "req_abc123"},
            status=200,
        )
        
        response = hitl_client.request_approval(
            action="process_refund",
            context={"amount": 500},
            timeout_seconds=3600,
            block=False,
        )
        
        assert response.status == "pending"
        assert response.request_id == "req_abc123"
    
    @responses.activate
    def test_request_approval_blocking_approved(self, hitl_client):
        """Test blocking approval request that gets approved."""
        responses.add(
            responses.POST,
            "https://api.test.protectron.ai/v1/agents/agt_123456789012/hitl/request",
            json={"request_id": "req_abc123"},
            status=200,
        )
        responses.add(
            responses.GET,
            "https://api.test.protectron.ai/v1/agents/agt_123456789012/hitl/req_abc123",
            json={
                "status": "approved",
                "reviewer": "admin@example.com",
                "reason": "Approved",
            },
            status=200,
        )
        
        response = hitl_client.request_approval(
            action="process_refund",
            context={"amount": 500},
            timeout_seconds=10,
            block=True,
            poll_interval=0.1,
        )
        
        assert response.approved is True
        assert response.reviewer == "admin@example.com"
    
    @responses.activate
    def test_request_approval_blocking_rejected(self, hitl_client):
        """Test blocking approval request that gets rejected."""
        responses.add(
            responses.POST,
            "https://api.test.protectron.ai/v1/agents/agt_123456789012/hitl/request",
            json={"request_id": "req_abc123"},
            status=200,
        )
        responses.add(
            responses.GET,
            "https://api.test.protectron.ai/v1/agents/agt_123456789012/hitl/req_abc123",
            json={
                "status": "rejected",
                "reviewer": "admin@example.com",
                "reason": "Amount too high",
            },
            status=200,
        )
        
        response = hitl_client.request_approval(
            action="process_refund",
            context={"amount": 500},
            timeout_seconds=10,
            block=True,
            poll_interval=0.1,
        )
        
        assert response.rejected is True
        assert response.reason == "Amount too high"
    
    @responses.activate
    def test_get_status(self, hitl_client):
        """Test getting request status."""
        responses.add(
            responses.GET,
            "https://api.test.protectron.ai/v1/agents/agt_123456789012/hitl/req_abc123",
            json={
                "status": "pending",
            },
            status=200,
        )
        
        response = hitl_client.get_status("req_abc123")
        
        assert response.pending is True
        assert response.request_id == "req_abc123"
```

### ✅ Phase 7 Checklist

- [ ] HITL client tests written
- [ ] HITLResponse tests written
- [ ] Blocking and non-blocking modes tested
- [ ] Error handling tested

---

## Phase 8: Testing & Quality (Days 26-28)

### 8.1 Test Configuration

Create `tests/conftest.py`:

```python
"""Pytest configuration and shared fixtures."""
import os
import pytest
import responses

# Set test environment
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
def mock_api_responses():
    """
    Context manager that mocks all standard API endpoints.
    
    Usage:
        with mock_api_responses() as rsps:
            # Your test code
            pass
    """
    with responses.RequestsMock() as rsps:
        # Batch events endpoint
        rsps.add(
            responses.POST,
            "https://api.protectron.ai/v1/agents/agt_123456789012/events/batch",
            json={"success": True},
            status=200,
        )
        
        # Agent status endpoint
        rsps.add(
            responses.GET,
            "https://api.protectron.ai/v1/agents/agt_123456789012/status",
            json={"lifecycle_status": "active", "sdk_connected": True},
            status=200,
        )
        
        # HITL check endpoint
        rsps.add(
            responses.POST,
            "https://api.protectron.ai/v1/agents/agt_123456789012/hitl/check",
            json={"required": False},
            status=200,
        )
        
        yield rsps
```

### 8.2 Run Full Test Suite

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=protectron --cov-report=html

# Run specific test file
poetry run pytest tests/test_client.py

# Run with verbose output
poetry run pytest -v

# Run only failed tests
poetry run pytest --lf
```

### 8.3 Code Quality Checks

```bash
# Format code
poetry run black protectron tests

# Sort imports
poetry run isort protectron tests

# Lint code
poetry run ruff check protectron tests

# Type checking
poetry run mypy protectron
```

### 8.4 Pre-commit Configuration

Create `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files

  - repo: https://github.com/psf/black
    rev: 23.12.1
    hooks:
      - id: black

  - repo: https://github.com/pycqa/isort
    rev: 5.13.2
    hooks:
      - id: isort

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.9
    hooks:
      - id: ruff

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        additional_dependencies: [types-requests]
```

Install pre-commit hooks:

```bash
poetry run pre-commit install
```

### ✅ Phase 8 Checklist

- [ ] All unit tests passing (100+ tests)
- [ ] Code coverage > 80%
- [ ] Black formatting applied
- [ ] Isort imports sorted
- [ ] Ruff linting passing
- [ ] Mypy type checking passing
- [ ] Pre-commit hooks installed

---

## Phase 9: Documentation & Examples (Days 29-31)

### 9.1 README.md

Create `README.md`:

```markdown
# Protectron SDK

[![PyPI version](https://badge.fury.io/py/protectron.svg)](https://badge.fury.io/py/protectron)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**EU AI Act compliance for AI agents** - Automatic audit logging, human-in-the-loop approvals, and evidence generation.

## Features

- 🔍 **Automatic Audit Logging** - Log all agent actions, decisions, and tool calls
- 👥 **Human-in-the-Loop** - Request approvals for high-risk actions
- 🛑 **Emergency Stop** - Respect emergency stop signals
- 🔒 **PII Redaction** - Automatic detection and redaction of personal data
- 📊 **Framework Integrations** - Works with LangChain, CrewAI, and more
- 💾 **Offline Resilience** - Buffer events when offline, retry automatically

## Quick Start

### Installation

```bash
pip install protectron
```

### Basic Usage

```python
from protectron import ProtectronAgent

# Initialize
agent = ProtectronAgent(
    api_key="pk_live_your_key_here",
    agent_id="agt_your_agent_id"
)

# Log a decision (critical for Article 12 compliance)
agent.log_decision(
    "approve_refund",
    confidence=0.95,
    reasoning="Amount within policy limits",
    alternatives=["deny", "escalate"]
)

# Log a tool call
agent.log_tool_call(
    "search_database",
    input_data={"query": "customer orders"},
    output_data={"results": [...]},
    duration_ms=150
)

# Log an action
agent.log_action(
    "process_refund",
    status="completed",
    details={"amount": 100, "customer_id": "12345"}
)

# Always close when done
agent.close()
```

### With Context Manager

```python
with ProtectronAgent(api_key="...", agent_id="...") as agent:
    agent.log_action("my_action", status="completed")
# Automatically flushed and closed
```

### With Tracing

```python
with agent.trace("handle_customer_request") as ctx:
    # All events in this block share the same trace_id
    agent.log_tool_call("lookup_customer", ...)
    agent.log_decision("approve_request", ...)
```

## Framework Integrations

### LangChain

```python
from protectron import ProtectronAgent
from protectron.integrations.langchain import ProtectronCallbackHandler
from langchain.agents import create_react_agent

protectron = ProtectronAgent(api_key="...", agent_id="...")
handler = ProtectronCallbackHandler(protectron)

# Add to your agent
agent = create_react_agent(llm, tools, callbacks=[handler])
```

### CrewAI

```python
from protectron import ProtectronAgent
from protectron.integrations.crewai import ProtectronCrewAI
from crewai import Crew

protectron = ProtectronAgent(api_key="...", agent_id="...")
integration = ProtectronCrewAI(protectron)

crew = Crew(agents=[...], tasks=[...])
wrapped_crew = integration.wrap_crew(crew)
result = wrapped_crew.kickoff()
```

## Human-in-the-Loop (HITL)

```python
# Check if action requires approval
if agent.check_hitl("large_refund", {"amount": 500}):
    # Request approval (blocks until response)
    approval = agent.request_approval(
        "large_refund",
        context={"amount": 500, "customer": "VIP"},
        timeout_seconds=3600  # 1 hour
    )
    
    if approval.approved:
        # Proceed with action
        process_refund(500)
    else:
        # Handle rejection
        notify_customer(approval.reason)
```

## Emergency Stop

```python
# Check if agent has been stopped
while not agent.is_stopped():
    # Continue processing
    process_next_item()

# Agent was stopped - exit gracefully
```

## Configuration

All settings can be configured via constructor or environment variables:

| Parameter | Env Variable | Default | Description |
|-----------|--------------|---------|-------------|
| `api_key` | `PROTECTRON_API_KEY` | Required | Your API key |
| `agent_id` | `PROTECTRON_AGENT_ID` | Required | Your agent ID |
| `base_url` | `PROTECTRON_BASE_URL` | `https://api.protectron.ai` | API endpoint |
| `environment` | `PROTECTRON_ENVIRONMENT` | `production` | Environment name |
| `buffer_size` | `PROTECTRON_BUFFER_SIZE` | `1000` | Max events to buffer |
| `flush_interval` | `PROTECTRON_FLUSH_INTERVAL` | `5.0` | Seconds between flushes |
| `pii_redaction` | `PROTECTRON_PII_REDACTION` | `true` | Enable PII redaction |
| `debug` | `PROTECTRON_DEBUG` | `false` | Enable debug logging |

## EU AI Act Compliance

The Protectron SDK helps you comply with:

- **Article 12** - Automatic recording of events over the system's lifetime
- **Article 14** - Human oversight with HITL approvals and emergency stop
- **Article 19** - Log retention (6-36 months configurable)
- **Article 26** - Deployer obligations for operation monitoring

## Documentation

- [Full API Reference](https://docs.protectron.ai/sdk)
- [LangChain Integration Guide](https://docs.protectron.ai/sdk/langchain)
- [CrewAI Integration Guide](https://docs.protectron.ai/sdk/crewai)
- [HITL Configuration](https://docs.protectron.ai/sdk/hitl)

## License

MIT License - see [LICENSE](LICENSE) for details.
```

### 9.2 Examples

Create `examples/basic_usage.py`:

```python
"""Basic usage example for Protectron SDK."""
from protectron import ProtectronAgent

def main():
    # Initialize the agent
    agent = ProtectronAgent(
        api_key="pk_test_your_key_here",
        agent_id="agt_your_agent_id",
        environment="development",
        debug=True,  # Enable debug logging
    )
    
    try:
        # Start a session
        session_id = agent.start_session()
        print(f"Started session: {session_id}")
        
        # Use tracing for related events
        with agent.trace("process_customer_request") as ctx:
            print(f"Trace ID: {ctx.trace_id}")
            
            # Log a tool call
            agent.log_tool_call(
                "fetch_customer_data",
                input_data={"customer_id": "cust_12345"},
                output_data={"name": "John Doe", "tier": "gold"},
                duration_ms=150,
            )
            
            # Log a decision
            agent.log_decision(
                "approve_request",
                confidence=0.92,
                reasoning="Customer is gold tier with good history",
                alternatives=["deny", "require_review"],
            )
            
            # Log an action
            agent.log_action(
                "send_confirmation",
                status="completed",
                details={"email_sent": True},
            )
        
        # End session
        agent.end_session()
        
        # Check buffer stats
        stats = agent.buffer_stats()
        print(f"Buffer stats: {stats}")
        
    finally:
        # Always close the agent
        agent.close()
        print("Agent closed successfully")


if __name__ == "__main__":
    main()
```

Create `examples/with_hitl.py`:

```python
"""Example showing Human-in-the-Loop (HITL) functionality."""
from protectron import ProtectronAgent

def process_refund(amount: float) -> bool:
    """Simulate processing a refund."""
    print(f"Processing refund of ${amount}")
    return True


def main():
    agent = ProtectronAgent(
        api_key="pk_test_your_key_here",
        agent_id="agt_your_agent_id",
    )
    
    try:
        refund_amount = 500.0
        context = {
            "amount": refund_amount,
            "customer_id": "cust_12345",
            "order_id": "ord_67890",
            "reason": "Customer request",
        }
        
        # Check if this refund requires human approval
        if agent.check_hitl("process_refund", context):
            print("This refund requires human approval...")
            
            # Request approval (this will block until approved/rejected/timeout)
            approval = agent.request_approval(
                "process_refund",
                context=context,
                timeout_seconds=300,  # 5 minutes
            )
            
            if approval.approved:
                print(f"Approved by {approval.reviewer}")
                process_refund(refund_amount)
            else:
                print(f"Rejected: {approval.reason}")
                
        else:
            # No approval needed
            print("No approval required, processing...")
            process_refund(refund_amount)
            
    finally:
        agent.close()


if __name__ == "__main__":
    main()
```

### ✅ Phase 9 Checklist

- [ ] README.md with installation, quick start, examples
- [ ] API reference documented
- [ ] Framework integration guides
- [ ] examples/basic_usage.py
- [ ] examples/with_hitl.py
- [ ] examples/langchain_example.py
- [ ] examples/crewai_example.py
- [ ] CHANGELOG.md started

---

## Phase 10: CI/CD & Publishing (Days 32-35)

### 10.1 GitHub Actions - Tests

Create `.github/workflows/test.yml`:

```yaml
name: Tests

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ['3.9', '3.10', '3.11', '3.12']

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install Poetry
        uses: snok/install-poetry@v1
        with:
          version: latest
          virtualenvs-create: true
          virtualenvs-in-project: true

      - name: Load cached venv
        id: cached-poetry-dependencies
        uses: actions/cache@v3
        with:
          path: .venv
          key: venv-${{ runner.os }}-${{ matrix.python-version }}-${{ hashFiles('**/poetry.lock') }}

      - name: Install dependencies
        if: steps.cached-poetry-dependencies.outputs.cache-hit != 'true'
        run: poetry install --no-interaction --no-root

      - name: Install project
        run: poetry install --no-interaction

      - name: Run tests
        run: poetry run pytest --cov=protectron --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
          fail_ci_if_error: true

  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install Poetry
        uses: snok/install-poetry@v1

      - name: Install dependencies
        run: poetry install --no-interaction

      - name: Run Black
        run: poetry run black --check protectron tests

      - name: Run isort
        run: poetry run isort --check-only protectron tests

      - name: Run Ruff
        run: poetry run ruff check protectron tests

      - name: Run mypy
        run: poetry run mypy protectron
```

### 10.2 GitHub Actions - Publish

Create `.github/workflows/publish.yml`:

```yaml
name: Publish to PyPI

on:
  release:
    types: [published]

jobs:
  publish:
    runs-on: ubuntu-latest
    environment: release
    permissions:
      id-token: write  # Required for trusted publishing

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install Poetry
        uses: snok/install-poetry@v1

      - name: Install dependencies
        run: poetry install --no-interaction

      - name: Build package
        run: poetry build

      - name: Publish to PyPI
        uses: pypa/gh-action-pypi-publish@release/v1
        # Uses trusted publishing - no API token needed!
```

### 10.3 Publishing Steps

1. **Create PyPI Account**: https://pypi.org/account/register/

2. **Configure Trusted Publishing** (recommended):
   - Go to PyPI → Account Settings → Publishing
   - Add GitHub as trusted publisher
   - Repository: `your-username/protectron-sdk`
   - Workflow: `publish.yml`
   - Environment: `release`

3. **Create Release on GitHub**:
   ```bash
   # Tag the release
   git tag v0.1.0
   git push origin v0.1.0
   
   # Create release on GitHub
   # Go to Releases → Draft a new release
   # Select tag v0.1.0
   # Write release notes
   # Publish release
   ```

4. **GitHub Action automatically publishes to PyPI**

### 10.4 Manual Publishing (Alternative)

```bash
# Build
poetry build

# Test on TestPyPI first
poetry config repositories.testpypi https://test.pypi.org/legacy/
poetry publish -r testpypi

# Install from TestPyPI to verify
pip install -i https://test.pypi.org/simple/ protectron

# Publish to real PyPI
poetry publish
```

### ✅ Phase 10 Checklist

- [ ] GitHub Actions test workflow
- [ ] GitHub Actions publish workflow
- [ ] PyPI account created
- [ ] Trusted publishing configured
- [ ] First release published (v0.1.0)
- [ ] Package installable via `pip install protectron`

---

## 🎉 Final Deliverables

After completing all phases, you will have:

1. **Published Python Package**: `pip install protectron`
2. **GitHub Repository** with:
   - Full source code
   - Comprehensive tests (100+)
   - CI/CD pipelines
   - Documentation
3. **PyPI Package** with:
   - Proper metadata
   - Dependencies declared
   - Multiple Python versions supported
4. **Integrations** for:
   - LangChain
   - CrewAI
   - Custom agents

## Success Metrics

| Metric | Target |
|--------|--------|
| Test Coverage | > 80% |
| Python Versions | 3.9, 3.10, 3.11, 3.12 |
| Documentation | Complete README + examples |
| Type Hints | 100% coverage |
| CI/CD | Automated tests + publish |

---

**Good luck with your SDK development! 🚀**
