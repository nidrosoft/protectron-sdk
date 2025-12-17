# Protectron SDK - Complete System Prompt for Cursor

**Version:** 1.0  
**Last Updated:** December 17, 2025  
**Purpose:** Comprehensive context for AI-assisted SDK development

---

## 🎯 Project Overview

You are building the **Protectron SDK** - a Python package that enables AI agent developers to automatically log actions, decisions, and tool calls for **EU AI Act compliance**.

### What is Protectron?

Protectron is an EU AI Act compliance platform. The **SDK** is the core integration that customers install in their AI agent code to:

1. **Automatically capture audit trail events** (Article 12 compliance)
2. **Enable Human-in-the-Loop (HITL) approval workflows** (Article 14 compliance)
3. **Support emergency stop functionality** (Article 14 compliance)
4. **Generate compliance evidence automatically** (Article 26 compliance)

### Why This Matters

The EU AI Act classifies AI Agents as **high-risk AI systems** requiring:
- Automatic recording of events over the system's lifetime (Article 12)
- Human oversight capabilities with intervention ability (Article 14)
- Minimum 6-month log retention (Article 19)
- Continuous operation monitoring (Article 26)

**Non-compliance penalties:** Up to €35 million or 7% of global annual revenue.

---

## 👥 Target Users

| User Type | Needs | SDK Features They'll Use |
|-----------|-------|--------------------------|
| **AI Developers** | Quick integration, minimal code changes | Decorators, framework integrations |
| **DevOps/SRE** | Reliability, observability | Buffering, health checks, metrics |
| **Compliance Teams** | Audit trails, evidence | Export, HITL, reporting |
| **Security Teams** | PII protection, access control | Redaction, API key management |

### Supported Frameworks

| Framework | Priority | Integration Type |
|-----------|----------|------------------|
| **LangChain** | P0 (Must have) | Callback handler |
| **CrewAI** | P0 (Must have) | Task callbacks |
| **AutoGen** | P1 (Should have) | Agent hooks |
| **OpenAI Assistants** | P1 (Should have) | Run step handlers |
| **Custom Agents** | P0 (Must have) | Decorators + manual logging |

---

## 📁 Project Structure

```
protectron-sdk/
├── protectron/
│   ├── __init__.py              # Public API exports
│   ├── client.py                # Main ProtectronAgent class
│   ├── events.py                # Event types, builders, validation
│   ├── transport.py             # HTTP client with retry logic
│   ├── buffer.py                # Offline event queue with persistence
│   ├── decorators.py            # @trace, @log_action decorators
│   ├── context.py               # Trace/Span context management
│   ├── config.py                # Configuration with validation
│   ├── exceptions.py            # Custom exception hierarchy
│   ├── hitl.py                  # Human-in-the-Loop client
│   ├── integrations/
│   │   ├── __init__.py
│   │   ├── base.py              # Base integration class
│   │   ├── langchain.py         # LangChain callback handler
│   │   ├── crewai.py            # CrewAI integration
│   │   ├── autogen.py           # AutoGen integration
│   │   └── openai_assistants.py # OpenAI Assistants integration
│   └── utils/
│       ├── __init__.py
│       ├── ids.py               # ID generation (evt_, trace_, etc.)
│       ├── pii.py               # PII detection and redaction
│       ├── retry.py             # Exponential backoff helper
│       ├── compression.py       # Gzip compression
│       └── fingerprint.py       # Event deduplication
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Pytest fixtures
│   ├── test_client.py
│   ├── test_events.py
│   ├── test_transport.py
│   ├── test_buffer.py
│   ├── test_hitl.py
│   ├── test_decorators.py
│   └── test_integrations/
│       ├── test_langchain.py
│       └── test_crewai.py
├── examples/
│   ├── basic_usage.py
│   ├── langchain_agent.py
│   ├── crewai_crew.py
│   ├── with_hitl.py
│   ├── custom_agent.py
│   └── multi_agent.py
├── docs/
│   ├── quickstart.md
│   ├── api-reference.md
│   ├── integrations/
│   │   ├── langchain.md
│   │   ├── crewai.md
│   │   └── autogen.md
│   └── advanced/
│       ├── hitl.md
│       ├── pii-redaction.md
│       └── offline-mode.md
├── pyproject.toml               # Poetry configuration
├── README.md                    # Main documentation
├── LICENSE                      # MIT License
├── CHANGELOG.md                 # Version history
├── .github/
│   └── workflows/
│       ├── test.yml             # CI tests
│       └── publish.yml          # PyPI publish
├── .gitignore
└── .env.example                 # Example environment variables
```

---

## 🔧 Core Implementation

### 1. Configuration (config.py)

```python
"""Configuration management with validation."""
from dataclasses import dataclass, field
from typing import Optional, List
import os

@dataclass
class ProtectronConfig:
    """SDK configuration with sensible defaults."""
    
    # Required
    api_key: str
    agent_id: str
    
    # Optional with defaults
    base_url: str = "https://api.protectron.ai"
    environment: str = "production"  # production, staging, development
    
    # Buffering
    buffer_size: int = 1000           # Max events to buffer offline
    flush_interval: float = 5.0       # Seconds between auto-flushes
    batch_size: int = 100             # Events per batch request
    
    # Resilience
    retry_attempts: int = 3           # Retries before buffering
    retry_base_delay: float = 1.0     # Base delay for exponential backoff
    timeout: float = 30.0             # Request timeout in seconds
    
    # Privacy
    pii_redaction_enabled: bool = True
    pii_patterns: List[str] = field(default_factory=lambda: [
        "email", "phone", "ssn", "credit_card", "ip_address"
    ])
    
    # Features
    compression_enabled: bool = True
    compression_threshold: int = 1024  # Bytes
    
    # Debug
    debug: bool = False
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        self._validate()
    
    def _validate(self):
        """Validate all configuration values."""
        if not self.api_key:
            raise ValueError("api_key is required")
        if not self.api_key.startswith(("pk_live_", "pk_test_")):
            raise ValueError("api_key must start with 'pk_live_' or 'pk_test_'")
        
        if not self.agent_id:
            raise ValueError("agent_id is required")
        if not self.agent_id.startswith("agt_"):
            raise ValueError("agent_id must start with 'agt_'")
        
        if self.buffer_size < 0:
            raise ValueError("buffer_size must be non-negative")
        if self.flush_interval <= 0:
            raise ValueError("flush_interval must be positive")
        if self.batch_size <= 0 or self.batch_size > 500:
            raise ValueError("batch_size must be between 1 and 500")
        
        if self.environment not in ("production", "staging", "development"):
            raise ValueError("environment must be production, staging, or development")
    
    @classmethod
    def from_env(cls) -> "ProtectronConfig":
        """Create config from environment variables."""
        return cls(
            api_key=os.environ["PROTECTRON_API_KEY"],
            agent_id=os.environ["PROTECTRON_AGENT_ID"],
            base_url=os.getenv("PROTECTRON_BASE_URL", "https://api.protectron.ai"),
            environment=os.getenv("PROTECTRON_ENVIRONMENT", "production"),
            debug=os.getenv("PROTECTRON_DEBUG", "").lower() == "true",
        )
```

### 2. Event Types (events.py)

```python
"""Event types and builders for audit logging."""
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Dict, Any, List
import json

from .utils.ids import generate_event_id, generate_span_id


class EventType(str, Enum):
    """All supported event types."""
    AGENT_INVOKED = "agent_invoked"
    AGENT_COMPLETED = "agent_completed"
    ACTION_STARTED = "action_started"
    ACTION_COMPLETED = "action_completed"
    DECISION_MADE = "decision"
    TOOL_CALL = "tool_call"
    LLM_CALL = "llm_call"
    HUMAN_OVERRIDE = "human_override"
    ESCALATION = "escalation"
    ERROR = "error"
    AGENT_DELEGATION = "agent_delegation"
    AGENT_STOPPED = "agent_stopped"
    HITL_REQUESTED = "hitl_requested"
    HITL_APPROVED = "hitl_approved"
    HITL_REJECTED = "hitl_rejected"
    HITL_TIMEOUT = "hitl_timeout"


class EventStatus(str, Enum):
    """Event outcome status."""
    SUCCESS = "success"
    FAILURE = "failure"
    PENDING = "pending"
    CANCELLED = "cancelled"


@dataclass
class Event:
    """
    Audit event following OpenTelemetry semantic conventions.
    
    Attributes align with the EU AI Act Article 12 requirements for
    automatic recording of events.
    """
    # Identification (required)
    event_type: EventType
    agent_id: str
    
    # Auto-generated
    event_id: str = field(default_factory=generate_event_id)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Tracing (for distributed tracing support)
    trace_id: Optional[str] = None
    span_id: str = field(default_factory=generate_span_id)
    parent_span_id: Optional[str] = None
    session_id: Optional[str] = None
    
    # Event details
    event_name: Optional[str] = None
    status: EventStatus = EventStatus.SUCCESS
    
    # Content (varies by event type)
    input_data: Optional[Dict[str, Any]] = None
    output_data: Optional[Dict[str, Any]] = None
    
    # Decision-specific
    decision: Optional[str] = None
    confidence: Optional[float] = None
    reasoning: Optional[str] = None
    alternatives: Optional[List[str]] = None
    
    # Tool-specific
    tool_name: Optional[str] = None
    
    # LLM-specific
    model: Optional[str] = None
    provider: Optional[str] = None
    tokens_input: Optional[int] = None
    tokens_output: Optional[int] = None
    
    # Performance
    duration_ms: Optional[int] = None
    
    # Human oversight
    override_by: Optional[str] = None
    override_reason: Optional[str] = None
    
    # Multi-agent
    delegated_to_agent: Optional[str] = None
    delegated_from_agent: Optional[str] = None
    
    # Error details
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    environment: str = "production"
    sdk_version: str = "1.0.0"
    
    # Internal flags
    _pii_redacted: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to API payload format."""
        data = {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "agent_id": self.agent_id,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "session_id": self.session_id,
            "event_name": self.event_name,
            "status": self.status.value,
            "attributes": {
                "gen_ai.operation.name": self.event_name,
                "gen_ai.agent.id": self.agent_id,
            },
            "context": {},
            "metadata": {
                **self.metadata,
                "environment": self.environment,
                "sdk_version": self.sdk_version,
                "pii_redacted": self._pii_redacted,
            }
        }
        
        # Add optional fields
        if self.input_data:
            data["context"]["input"] = self.input_data
        if self.output_data:
            data["context"]["output"] = self.output_data
        if self.decision:
            data["context"]["decision"] = self.decision
        if self.confidence is not None:
            data["context"]["confidence"] = self.confidence
        if self.reasoning:
            data["context"]["reasoning"] = self.reasoning
        if self.alternatives:
            data["context"]["alternatives_considered"] = self.alternatives
        if self.tool_name:
            data["attributes"]["gen_ai.tool.name"] = self.tool_name
        if self.model:
            data["attributes"]["gen_ai.request.model"] = self.model
        if self.provider:
            data["attributes"]["gen_ai.provider.name"] = self.provider
        if self.tokens_input is not None:
            data["attributes"]["gen_ai.usage.input_tokens"] = self.tokens_input
        if self.tokens_output is not None:
            data["attributes"]["gen_ai.usage.output_tokens"] = self.tokens_output
        if self.duration_ms is not None:
            data["duration_ms"] = self.duration_ms
        if self.error_type:
            data["error"] = {
                "type": self.error_type,
                "message": self.error_message,
                "stack_trace": self.stack_trace,
            }
        
        return data
    
    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), default=str)


class EventBuilder:
    """Fluent builder for creating events."""
    
    def __init__(self, event_type: EventType, agent_id: str):
        self._event_type = event_type
        self._agent_id = agent_id
        self._kwargs: Dict[str, Any] = {}
    
    def with_trace(self, trace_id: str, parent_span_id: Optional[str] = None) -> "EventBuilder":
        self._kwargs["trace_id"] = trace_id
        self._kwargs["parent_span_id"] = parent_span_id
        return self
    
    def with_session(self, session_id: str) -> "EventBuilder":
        self._kwargs["session_id"] = session_id
        return self
    
    def with_input(self, data: Dict[str, Any]) -> "EventBuilder":
        self._kwargs["input_data"] = data
        return self
    
    def with_output(self, data: Dict[str, Any]) -> "EventBuilder":
        self._kwargs["output_data"] = data
        return self
    
    def with_decision(
        self, 
        decision: str, 
        confidence: float, 
        reasoning: str,
        alternatives: Optional[List[str]] = None
    ) -> "EventBuilder":
        self._kwargs["decision"] = decision
        self._kwargs["confidence"] = confidence
        self._kwargs["reasoning"] = reasoning
        self._kwargs["alternatives"] = alternatives
        return self
    
    def with_tool(self, name: str) -> "EventBuilder":
        self._kwargs["tool_name"] = name
        return self
    
    def with_llm(
        self, 
        model: str, 
        provider: str,
        tokens_in: Optional[int] = None,
        tokens_out: Optional[int] = None
    ) -> "EventBuilder":
        self._kwargs["model"] = model
        self._kwargs["provider"] = provider
        self._kwargs["tokens_input"] = tokens_in
        self._kwargs["tokens_output"] = tokens_out
        return self
    
    def with_duration(self, ms: int) -> "EventBuilder":
        self._kwargs["duration_ms"] = ms
        return self
    
    def with_error(
        self, 
        error_type: str, 
        message: str, 
        stack_trace: Optional[str] = None
    ) -> "EventBuilder":
        self._kwargs["status"] = EventStatus.FAILURE
        self._kwargs["error_type"] = error_type
        self._kwargs["error_message"] = message
        self._kwargs["stack_trace"] = stack_trace
        return self
    
    def with_metadata(self, **kwargs) -> "EventBuilder":
        self._kwargs.setdefault("metadata", {}).update(kwargs)
        return self
    
    def build(self) -> Event:
        return Event(
            event_type=self._event_type,
            agent_id=self._agent_id,
            **self._kwargs
        )
```

### 3. Main Client (client.py)

```python
"""Main Protectron SDK client."""
import atexit
import logging
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Generator

from .config import ProtectronConfig
from .events import Event, EventType, EventStatus, EventBuilder
from .transport import Transport
from .buffer import EventBuffer
from .hitl import HITLClient, HITLRequest, HITLResponse
from .context import TraceContext, get_current_context, set_current_context
from .utils.ids import generate_trace_id, generate_session_id
from .utils.pii import PIIRedactor
from .exceptions import (
    ProtectronError,
    AgentStoppedError,
    HITLTimeoutError,
    ConfigurationError,
)

logger = logging.getLogger("protectron")


class ProtectronAgent:
    """
    Main SDK client for EU AI Act compliant audit logging.
    
    Example:
        ```python
        from protectron import ProtectronAgent
        
        agent = ProtectronAgent(
            api_key="pk_live_xxxx",
            agent_id="agt_xxxx"
        )
        
        # Log events
        agent.log_action("process_refund", status="completed", details={"amount": 100})
        
        # With HITL
        if agent.check_hitl("process_refund", {"amount": 500}):
            approval = agent.request_approval("process_refund", {"amount": 500})
            if approval.approved:
                # proceed
                pass
        
        # Always flush on shutdown
        agent.close()
        ```
    """
    
    VERSION = "1.0.0"
    
    def __init__(
        self,
        api_key: str,
        agent_id: str,
        *,
        base_url: str = "https://api.protectron.ai",
        environment: str = "production",
        buffer_size: int = 1000,
        flush_interval: float = 5.0,
        batch_size: int = 100,
        retry_attempts: int = 3,
        pii_redaction: bool = True,
        debug: bool = False,
        **kwargs
    ):
        """
        Initialize the Protectron SDK client.
        
        Args:
            api_key: Your Protectron API key (pk_live_xxx or pk_test_xxx)
            agent_id: Your agent ID (agt_xxx)
            base_url: API base URL (default: https://api.protectron.ai)
            environment: Environment name (production/staging/development)
            buffer_size: Max events to buffer when offline
            flush_interval: Seconds between automatic flushes
            batch_size: Events per batch request
            retry_attempts: Retries before buffering
            pii_redaction: Enable automatic PII redaction
            debug: Enable debug logging
        """
        # Build config
        self.config = ProtectronConfig(
            api_key=api_key,
            agent_id=agent_id,
            base_url=base_url,
            environment=environment,
            buffer_size=buffer_size,
            flush_interval=flush_interval,
            batch_size=batch_size,
            retry_attempts=retry_attempts,
            pii_redaction_enabled=pii_redaction,
            debug=debug,
            **kwargs
        )
        
        # Setup logging
        if debug:
            logging.basicConfig(level=logging.DEBUG)
            logger.setLevel(logging.DEBUG)
        
        # Initialize components
        self._transport = Transport(self.config)
        self._buffer = EventBuffer(max_size=buffer_size)
        self._hitl = HITLClient(self._transport, agent_id)
        self._pii_redactor = PIIRedactor() if pii_redaction else None
        
        # State
        self._agent_id = agent_id
        self._environment = environment
        self._session_id: Optional[str] = None
        self._stopped = False
        self._closed = False
        
        # Background flush thread
        self._flush_thread: Optional[threading.Thread] = None
        self._flush_stop_event = threading.Event()
        self._start_flush_thread()
        
        # Register cleanup
        atexit.register(self.close)
        
        logger.info(f"Protectron SDK initialized for agent {agent_id}")
    
    # =========================================================================
    # Session Management
    # =========================================================================
    
    def start_session(self, session_id: Optional[str] = None) -> str:
        """Start a new session and return the session ID."""
        self._session_id = session_id or generate_session_id()
        logger.debug(f"Started session: {self._session_id}")
        return self._session_id
    
    def end_session(self) -> None:
        """End the current session."""
        if self._session_id:
            self.flush()
            logger.debug(f"Ended session: {self._session_id}")
            self._session_id = None
    
    # =========================================================================
    # Tracing Context
    # =========================================================================
    
    @contextmanager
    def trace(
        self, 
        name: str,
        trace_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Generator[TraceContext, None, None]:
        """
        Context manager for tracing a complete agent invocation.
        
        Example:
            ```python
            with agent.trace("handle_customer_request") as ctx:
                # All events within this block share the same trace_id
                agent.log_tool_call("search_database", ...)
                agent.log_decision("approve_refund", ...)
            ```
        """
        ctx = TraceContext(
            trace_id=trace_id or generate_trace_id(),
            name=name,
            agent_id=self._agent_id,
            session_id=self._session_id,
        )
        
        # Log agent invocation
        self._log_event(
            EventType.AGENT_INVOKED,
            event_name=name,
            trace_id=ctx.trace_id,
            metadata=metadata or {}
        )
        
        start_time = time.time()
        token = set_current_context(ctx)
        
        try:
            yield ctx
            status = EventStatus.SUCCESS
            error = None
        except Exception as e:
            status = EventStatus.FAILURE
            error = e
            raise
        finally:
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Log agent completion
            self._log_event(
                EventType.AGENT_COMPLETED,
                event_name=name,
                trace_id=ctx.trace_id,
                status=status,
                duration_ms=duration_ms,
                error_type=type(error).__name__ if error else None,
                error_message=str(error) if error else None,
            )
            
            # Reset context
            set_current_context(token)
    
    # =========================================================================
    # Logging Methods
    # =========================================================================
    
    def log_action(
        self,
        action: str,
        *,
        status: str = "completed",
        details: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[int] = None,
        tokens_used: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log an action taken by the agent.
        
        Args:
            action: Name of the action (e.g., "process_refund")
            status: Outcome status ("completed", "failed", "pending")
            details: Action-specific details
            duration_ms: How long the action took
            tokens_used: Tokens consumed (if applicable)
            metadata: Additional metadata
        
        Returns:
            The event ID
        """
        self._check_not_stopped()
        
        event_status = {
            "completed": EventStatus.SUCCESS,
            "failed": EventStatus.FAILURE,
            "pending": EventStatus.PENDING,
        }.get(status, EventStatus.SUCCESS)
        
        return self._log_event(
            EventType.ACTION_COMPLETED,
            event_name=action,
            status=event_status,
            output_data=details,
            duration_ms=duration_ms,
            tokens_output=tokens_used,
            metadata=metadata or {},
        )
    
    def log_decision(
        self,
        decision: str,
        *,
        confidence: float,
        reasoning: str,
        alternatives: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log a decision made by the agent.
        
        This is critical for Article 12 compliance - decisions must be
        traceable with their reasoning.
        
        Args:
            decision: The decision made (e.g., "escalate_to_human")
            confidence: Confidence score (0.0 to 1.0)
            reasoning: Explanation of why this decision was made
            alternatives: Other options that were considered
            context: Input context that led to this decision
            metadata: Additional metadata
        
        Returns:
            The event ID
        """
        self._check_not_stopped()
        
        return self._log_event(
            EventType.DECISION_MADE,
            event_name=decision,
            decision=decision,
            confidence=confidence,
            reasoning=reasoning,
            alternatives=alternatives,
            input_data=context,
            metadata=metadata or {},
        )
    
    def log_tool_call(
        self,
        tool_name: str,
        *,
        input_data: Optional[Dict[str, Any]] = None,
        output_data: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[int] = None,
        success: bool = True,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log a tool/API call made by the agent.
        
        Args:
            tool_name: Name of the tool (e.g., "search_database")
            input_data: Input parameters
            output_data: Output/response data
            duration_ms: Call duration
            success: Whether the call succeeded
            error: Error message if failed
            metadata: Additional metadata
        
        Returns:
            The event ID
        """
        self._check_not_stopped()
        
        return self._log_event(
            EventType.TOOL_CALL,
            event_name=tool_name,
            tool_name=tool_name,
            input_data=input_data,
            output_data=output_data,
            duration_ms=duration_ms,
            status=EventStatus.SUCCESS if success else EventStatus.FAILURE,
            error_message=error,
            metadata=metadata or {},
        )
    
    def log_llm_call(
        self,
        model: str,
        provider: str,
        *,
        prompt: Optional[str] = None,
        response: Optional[str] = None,
        tokens_input: Optional[int] = None,
        tokens_output: Optional[int] = None,
        duration_ms: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log an LLM API call.
        
        Args:
            model: Model name (e.g., "gpt-4")
            provider: Provider name (e.g., "openai")
            prompt: Input prompt (will be redacted if PII detected)
            response: Model response
            tokens_input: Input tokens
            tokens_output: Output tokens
            duration_ms: Call duration
            metadata: Additional metadata
        
        Returns:
            The event ID
        """
        self._check_not_stopped()
        
        return self._log_event(
            EventType.LLM_CALL,
            event_name=f"{provider}/{model}",
            model=model,
            provider=provider,
            input_data={"prompt": prompt} if prompt else None,
            output_data={"response": response} if response else None,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            duration_ms=duration_ms,
            metadata=metadata or {},
        )
    
    def log_error(
        self,
        error_type: str,
        message: str,
        *,
        stack_trace: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log an error that occurred.
        
        Args:
            error_type: Exception type name
            message: Error message
            stack_trace: Full stack trace
            context: Context when error occurred
            metadata: Additional metadata
        
        Returns:
            The event ID
        """
        return self._log_event(
            EventType.ERROR,
            event_name=error_type,
            status=EventStatus.FAILURE,
            error_type=error_type,
            error_message=message,
            stack_trace=stack_trace,
            input_data=context,
            metadata=metadata or {},
        )
    
    def log_delegation(
        self,
        to_agent_id: str,
        task: str,
        *,
        context: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log delegation to another agent (for multi-agent systems).
        
        Args:
            to_agent_id: ID of the agent being delegated to
            task: Description of the delegated task
            context: Context being passed
            metadata: Additional metadata
        
        Returns:
            The event ID
        """
        self._check_not_stopped()
        
        return self._log_event(
            EventType.AGENT_DELEGATION,
            event_name=task,
            delegated_to_agent=to_agent_id,
            input_data=context,
            metadata=metadata or {},
        )
    
    # =========================================================================
    # Human-in-the-Loop (HITL)
    # =========================================================================
    
    def check_hitl(
        self,
        action: str,
        context: Dict[str, Any],
    ) -> bool:
        """
        Check if an action requires human approval.
        
        Args:
            action: The action name
            context: Action context (used to evaluate rules)
        
        Returns:
            True if human approval is required
        """
        self._check_not_stopped()
        return self._hitl.check_required(action, context)
    
    def request_approval(
        self,
        action: str,
        context: Dict[str, Any],
        *,
        timeout_seconds: int = 3600,
        block: bool = True,
    ) -> HITLResponse:
        """
        Request human approval for an action.
        
        Args:
            action: The action requiring approval
            context: Full context for the reviewer
            timeout_seconds: How long to wait for approval
            block: If True, wait for response; if False, return immediately
        
        Returns:
            HITLResponse with approval status
        
        Raises:
            HITLTimeoutError: If approval times out
        """
        self._check_not_stopped()
        
        # Log the request
        request_event_id = self._log_event(
            EventType.HITL_REQUESTED,
            event_name=action,
            input_data=context,
        )
        
        # Make the request
        response = self._hitl.request_approval(
            action=action,
            context=context,
            timeout_seconds=timeout_seconds,
            block=block,
        )
        
        # Log the outcome
        if response.status == "approved":
            self._log_event(
                EventType.HITL_APPROVED,
                event_name=action,
                override_by=response.reviewer,
                override_reason=response.reason,
            )
        elif response.status == "rejected":
            self._log_event(
                EventType.HITL_REJECTED,
                event_name=action,
                override_by=response.reviewer,
                override_reason=response.reason,
            )
        elif response.status == "timeout":
            self._log_event(
                EventType.HITL_TIMEOUT,
                event_name=action,
            )
        
        return response
    
    def log_human_override(
        self,
        action: str,
        original_decision: str,
        override_decision: str,
        *,
        reviewer: str,
        reason: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log when a human overrides an agent decision.
        
        Args:
            action: The action that was overridden
            original_decision: What the agent decided
            override_decision: What the human decided
            reviewer: Email/ID of the reviewer
            reason: Explanation for the override
            metadata: Additional metadata
        
        Returns:
            The event ID
        """
        return self._log_event(
            EventType.HUMAN_OVERRIDE,
            event_name=action,
            decision=override_decision,
            reasoning=reason,
            override_by=reviewer,
            override_reason=reason,
            input_data={"original_decision": original_decision},
            metadata=metadata or {},
        )
    
    # =========================================================================
    # Agent Status
    # =========================================================================
    
    def is_stopped(self) -> bool:
        """
        Check if the agent has been emergency stopped.
        
        Call this periodically to respect emergency stop commands.
        
        Returns:
            True if agent should stop operations
        """
        if self._stopped:
            return True
        
        # Check with backend
        try:
            status = self._transport.get_agent_status()
            if status.get("lifecycle_status") in ("paused", "archived"):
                self._stopped = True
                return True
            return False
        except Exception as e:
            logger.warning(f"Failed to check agent status: {e}")
            return False
    
    def _check_not_stopped(self) -> None:
        """Raise if agent is stopped."""
        if self.is_stopped():
            raise AgentStoppedError(
                "Agent has been stopped. No further actions allowed."
            )
    
    # =========================================================================
    # Lifecycle
    # =========================================================================
    
    def flush(self) -> int:
        """
        Flush all buffered events to the server.
        
        Returns:
            Number of events flushed
        """
        events = self._buffer.get_batch(self.config.batch_size)
        if not events:
            return 0
        
        total_flushed = 0
        while events:
            try:
                self._transport.send_batch(events)
                total_flushed += len(events)
                events = self._buffer.get_batch(self.config.batch_size)
            except Exception as e:
                logger.error(f"Failed to flush events: {e}")
                # Put events back in buffer
                for event in events:
                    self._buffer.add(event)
                break
        
        logger.debug(f"Flushed {total_flushed} events")
        return total_flushed
    
    def close(self) -> None:
        """
        Gracefully shutdown the SDK.
        
        - Stops the background flush thread
        - Flushes remaining events
        - Closes connections
        """
        if self._closed:
            return
        
        logger.info("Shutting down Protectron SDK...")
        
        # Stop flush thread
        self._flush_stop_event.set()
        if self._flush_thread and self._flush_thread.is_alive():
            self._flush_thread.join(timeout=5.0)
        
        # Final flush
        self.flush()
        
        # Close transport
        self._transport.close()
        
        self._closed = True
        logger.info("Protectron SDK shutdown complete")
    
    # =========================================================================
    # Internal Methods
    # =========================================================================
    
    def _log_event(
        self,
        event_type: EventType,
        **kwargs
    ) -> str:
        """Internal method to create and queue an event."""
        # Get current trace context
        ctx = get_current_context()
        
        # Build event
        event = Event(
            event_type=event_type,
            agent_id=self._agent_id,
            trace_id=kwargs.pop("trace_id", ctx.trace_id if ctx else None),
            parent_span_id=ctx.current_span_id if ctx else None,
            session_id=self._session_id,
            environment=self._environment,
            sdk_version=self.VERSION,
            **kwargs
        )
        
        # Apply PII redaction
        if self._pii_redactor:
            event = self._pii_redactor.redact_event(event)
        
        # Queue for sending
        self._buffer.add(event)
        
        logger.debug(f"Logged event: {event.event_id} ({event_type.value})")
        return event.event_id
    
    def _start_flush_thread(self) -> None:
        """Start background thread for periodic flushing."""
        def flush_loop():
            while not self._flush_stop_event.wait(self.config.flush_interval):
                try:
                    self.flush()
                except Exception as e:
                    logger.error(f"Background flush error: {e}")
        
        self._flush_thread = threading.Thread(
            target=flush_loop,
            name="protectron-flush",
            daemon=True
        )
        self._flush_thread.start()
    
    # =========================================================================
    # Context Manager Support
    # =========================================================================
    
    def __enter__(self) -> "ProtectronAgent":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
```

### 4. Transport Layer (transport.py)

```python
"""HTTP transport with retry logic and error handling."""
import gzip
import json
import logging
import time
from typing import List, Dict, Any, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import ProtectronConfig
from .events import Event
from .exceptions import (
    TransportError,
    AuthenticationError,
    RateLimitError,
    ServerError,
)

logger = logging.getLogger("protectron.transport")


class Transport:
    """HTTP transport with retry logic and compression."""
    
    def __init__(self, config: ProtectronConfig):
        self.config = config
        self._session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with retry configuration."""
        session = requests.Session()
        
        # Configure retries for certain status codes
        retry_strategy = Retry(
            total=self.config.retry_attempts,
            backoff_factor=self.config.retry_base_delay,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["POST", "GET"],
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        
        # Set default headers
        session.headers.update({
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
            "User-Agent": f"protectron-sdk-python/1.0.0",
            "X-Agent-ID": self.config.agent_id,
        })
        
        return session
    
    def send_event(self, event: Event) -> bool:
        """Send a single event."""
        return self.send_batch([event])
    
    def send_batch(self, events: List[Event]) -> bool:
        """
        Send a batch of events.
        
        Args:
            events: List of events to send
        
        Returns:
            True if successful
        
        Raises:
            TransportError: On transport failures
            AuthenticationError: On auth failures
            RateLimitError: When rate limited
        """
        if not events:
            return True
        
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/events/batch"
        payload = {"events": [e.to_dict() for e in events]}
        
        # Compress if needed
        body = json.dumps(payload)
        headers = {}
        
        if self.config.compression_enabled and len(body) > self.config.compression_threshold:
            body = gzip.compress(body.encode())
            headers["Content-Encoding"] = "gzip"
            headers["Content-Type"] = "application/json"
        
        try:
            response = self._session.post(
                url,
                data=body,
                headers=headers,
                timeout=self.config.timeout,
            )
            
            if response.status_code == 200:
                logger.debug(f"Successfully sent {len(events)} events")
                return True
            elif response.status_code == 401:
                raise AuthenticationError("Invalid API key")
            elif response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "60")
                raise RateLimitError(f"Rate limited. Retry after {retry_after}s")
            elif response.status_code >= 500:
                raise ServerError(f"Server error: {response.status_code}")
            else:
                raise TransportError(f"Unexpected status: {response.status_code}")
                
        except requests.RequestException as e:
            raise TransportError(f"Request failed: {e}") from e
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get current agent status from the server."""
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/status"
        
        try:
            response = self._session.get(url, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise TransportError(f"Failed to get agent status: {e}") from e
    
    def check_hitl(self, action: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Check if action requires HITL approval."""
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/hitl/check"
        
        try:
            response = self._session.post(
                url,
                json={"action": action, "context": context},
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise TransportError(f"HITL check failed: {e}") from e
    
    def request_hitl_approval(
        self,
        action: str,
        context: Dict[str, Any],
        timeout_seconds: int,
    ) -> Dict[str, Any]:
        """Request HITL approval."""
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/hitl/request"
        
        try:
            response = self._session.post(
                url,
                json={
                    "action": action,
                    "context": context,
                    "timeout_seconds": timeout_seconds,
                },
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise TransportError(f"HITL request failed: {e}") from e
    
    def poll_hitl_status(self, request_id: str) -> Dict[str, Any]:
        """Poll for HITL approval status."""
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/hitl/{request_id}"
        
        try:
            response = self._session.get(url, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise TransportError(f"HITL poll failed: {e}") from e
    
    def close(self) -> None:
        """Close the transport session."""
        self._session.close()
```

### 5. Event Buffer (buffer.py)

```python
"""Thread-safe event buffer with disk persistence."""
import json
import logging
import os
import threading
from collections import deque
from pathlib import Path
from typing import List, Optional

from .events import Event

logger = logging.getLogger("protectron.buffer")


class EventBuffer:
    """
    Thread-safe event buffer with optional disk persistence.
    
    When events can't be sent (network issues), they're buffered here
    and retried on the next flush.
    """
    
    def __init__(
        self,
        max_size: int = 1000,
        persist_path: Optional[str] = None,
    ):
        """
        Initialize the event buffer.
        
        Args:
            max_size: Maximum events to buffer (oldest dropped when full)
            persist_path: Optional path for disk persistence
        """
        self._buffer: deque = deque(maxlen=max_size)
        self._lock = threading.Lock()
        self._persist_path = Path(persist_path) if persist_path else None
        self._max_size = max_size
        
        # Load any persisted events
        if self._persist_path and self._persist_path.exists():
            self._load_from_disk()
    
    def add(self, event: Event) -> None:
        """
        Add an event to the buffer.
        
        Thread-safe. If buffer is full, oldest event is dropped.
        """
        with self._lock:
            self._buffer.append(event)
            
            if len(self._buffer) >= self._max_size:
                logger.warning(
                    f"Buffer at capacity ({self._max_size}). "
                    "Oldest events may be dropped."
                )
    
    def add_many(self, events: List[Event]) -> None:
        """Add multiple events to the buffer."""
        with self._lock:
            self._buffer.extend(events)
    
    def get_batch(self, size: int) -> List[Event]:
        """
        Get a batch of events from the buffer.
        
        Events are removed from the buffer. If sending fails,
        use add_many() to put them back.
        
        Args:
            size: Maximum number of events to return
        
        Returns:
            List of events (may be less than size)
        """
        with self._lock:
            batch = []
            for _ in range(min(size, len(self._buffer))):
                batch.append(self._buffer.popleft())
            return batch
    
    def peek(self, size: int) -> List[Event]:
        """Peek at events without removing them."""
        with self._lock:
            return list(self._buffer)[:size]
    
    def size(self) -> int:
        """Get current buffer size."""
        with self._lock:
            return len(self._buffer)
    
    def is_empty(self) -> bool:
        """Check if buffer is empty."""
        with self._lock:
            return len(self._buffer) == 0
    
    def clear(self) -> int:
        """Clear the buffer and return count of cleared events."""
        with self._lock:
            count = len(self._buffer)
            self._buffer.clear()
            return count
    
    def persist_to_disk(self) -> None:
        """
        Persist buffer contents to disk for crash recovery.
        
        Call this periodically or on shutdown.
        """
        if not self._persist_path:
            return
        
        with self._lock:
            events_data = [e.to_dict() for e in self._buffer]
        
        try:
            self._persist_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._persist_path, "w") as f:
                json.dump(events_data, f)
            logger.debug(f"Persisted {len(events_data)} events to disk")
        except Exception as e:
            logger.error(f"Failed to persist events: {e}")
    
    def _load_from_disk(self) -> None:
        """Load persisted events from disk."""
        try:
            with open(self._persist_path, "r") as f:
                events_data = json.load(f)
            
            # Note: This is a simplified load - in production you'd
            # properly deserialize Event objects
            logger.info(f"Loaded {len(events_data)} persisted events")
            
            # Clear the file after loading
            self._persist_path.unlink()
            
        except Exception as e:
            logger.error(f"Failed to load persisted events: {e}")
```

### 6. LangChain Integration (integrations/langchain.py)

```python
"""LangChain callback handler for automatic audit logging."""
import time
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from langchain.callbacks.base import BaseCallbackHandler
from langchain.schema import AgentAction, AgentFinish, LLMResult

from ..client import ProtectronAgent
from ..events import EventType
from ..utils.ids import generate_trace_id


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
    ):
        """
        Initialize the callback handler.
        
        Args:
            agent: ProtectronAgent instance
            log_prompts: Whether to log LLM prompts
            log_responses: Whether to log LLM responses
        """
        self.agent = agent
        self.log_prompts = log_prompts
        self.log_responses = log_responses
        
        # Track timing
        self._call_starts: Dict[str, float] = {}
        self._current_trace_id: Optional[str] = None
    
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
        # Chain completion is logged implicitly through agent events
    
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
        response: LLMResult,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when LLM finishes generating."""
        duration_ms = self._get_duration(str(run_id))
        
        # Extract model info
        model = "unknown"
        provider = "unknown"
        
        if response.llm_output:
            model = response.llm_output.get("model_name", model)
            provider = response.llm_output.get("provider", provider)
        
        # Extract token usage
        tokens_in = None
        tokens_out = None
        
        if response.llm_output and "token_usage" in response.llm_output:
            usage = response.llm_output["token_usage"]
            tokens_in = usage.get("prompt_tokens")
            tokens_out = usage.get("completion_tokens")
        
        # Get response text
        response_text = None
        if self.log_responses and response.generations:
            response_text = response.generations[0][0].text if response.generations[0] else None
        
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
    
    def on_tool_end(
        self,
        output: str,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        name: str = "unknown",
        **kwargs,
    ) -> None:
        """Called when a tool finishes."""
        duration_ms = self._get_duration(str(run_id))
        
        self.agent.log_tool_call(
            tool_name=name,
            output_data={"result": output} if output else None,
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
        self.agent.log_tool_call(
            tool_name="unknown",
            success=False,
            error=str(error),
        )
    
    # =========================================================================
    # Agent Events
    # =========================================================================
    
    def on_agent_action(
        self,
        action: AgentAction,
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
                "tool_input": str(action.tool_input),
            },
        )
    
    def on_agent_finish(
        self,
        finish: AgentFinish,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs,
    ) -> None:
        """Called when agent finishes."""
        duration_ms = self._get_duration(str(run_id))
        
        self.agent.log_action(
            action="agent_complete",
            status="completed",
            details={
                "output": finish.return_values,
            },
            duration_ms=duration_ms,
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

---

## 📡 API Reference

### Backend Endpoints (SDK will communicate with)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/agents/{id}/events` | POST | Ingest single event |
| `/v1/agents/{id}/events/batch` | POST | Batch ingest events |
| `/v1/agents/{id}/status` | GET | Check agent status (emergency stop) |
| `/v1/agents/{id}/hitl/check` | POST | Check if action needs HITL approval |
| `/v1/agents/{id}/hitl/request` | POST | Request HITL approval |
| `/v1/agents/{id}/hitl/{request_id}` | GET | Poll for approval status |

### Event Schema (OpenTelemetry Aligned)

```json
{
  "event_id": "evt_9x8k2mN4pQ7r",
  "trace_id": "trace_abc123def456",
  "span_id": "span_xyz789",
  "parent_span_id": "span_abc123",
  "timestamp": "2025-12-16T14:23:03.847Z",
  "agent_id": "agt_k8x72mN4pQ7rS9tU",
  "session_id": "sess_8x7k2mN4",
  "event_type": "decision",
  "event_name": "escalate_to_human",
  "status": "success",
  "attributes": {
    "gen_ai.operation.name": "escalate_to_human",
    "gen_ai.agent.id": "agt_k8x72mN4pQ7rS9tU",
    "gen_ai.provider.name": "langchain",
    "gen_ai.request.model": "gpt-4",
    "gen_ai.usage.input_tokens": 847,
    "gen_ai.usage.output_tokens": 234
  },
  "context": {
    "input": {"query": "I want a refund"},
    "output": {"decision": "escalate_to_human"},
    "confidence": 0.94,
    "reasoning": "Refund amount exceeds threshold",
    "alternatives_considered": ["continue_conversation", "deny_refund"]
  },
  "duration_ms": 1234,
  "metadata": {
    "environment": "production",
    "sdk_version": "1.0.0",
    "pii_redacted": true
  }
}
```

### Rate Limits

| Tier | Events/Second | Events/Day | Batch Size |
|------|---------------|------------|------------|
| Starter | 10 | 50,000 | 50 |
| Growth | 50 | 500,000 | 100 |
| Scale | 200 | 2,000,000 | 200 |
| Enterprise | Custom | Custom | Custom |

---

## 🛡️ Key Principles

1. **Zero-config for basic usage** - Just API key and agent ID required
2. **Non-blocking** - Never slow down the agent's primary operations
3. **Fail-safe** - Network issues don't crash the agent
4. **Privacy-aware** - PII redaction enabled by default
5. **Framework-agnostic** - Works with any Python agent
6. **Article 12 compliant** - Automatic, timestamped, traceable logging
7. **Article 14 ready** - HITL and emergency stop support

---

## ⚠️ Critical Implementation Notes

1. **API Key Security**: Never log or expose API keys. Store in environment variables.

2. **Thread Safety**: All public methods must be thread-safe. Use locks where needed.

3. **Graceful Degradation**: If API is unreachable, buffer events locally. Never raise exceptions that could crash the user's agent.

4. **PII Handling**: Default to redacting PII. Use pattern matching for emails, phones, SSNs, credit cards.

5. **Event Deduplication**: Use event_id fingerprinting to prevent duplicate events.

6. **Compression**: Gzip payloads over 1KB to reduce bandwidth.

7. **Timeouts**: All HTTP calls must have timeouts. Never block indefinitely.

8. **Logging**: Use Python logging, not print(). Let users configure log level.

---

## 🧪 Testing Strategy

1. **Unit Tests**: Test each class in isolation with mocks
2. **Integration Tests**: Test with mock HTTP server
3. **Resilience Tests**: Test offline buffering, retry logic
4. **Framework Tests**: Test LangChain/CrewAI integrations
5. **Load Tests**: Verify performance under high event volume

---

## 📚 Documentation Requirements

1. **README.md**: Quick start, installation, basic usage
2. **API Reference**: All public classes and methods
3. **Framework Guides**: Step-by-step for each framework
4. **Advanced Topics**: HITL, PII redaction, offline mode
5. **Examples**: Working code for common scenarios

---

*This system prompt should be used when starting SDK development in Cursor or any AI coding assistant.*
