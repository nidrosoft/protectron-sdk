# Protectron SDK - Implementation Phases Guide (Part 1)

**Version:** 1.0  
**Total Duration:** 4-5 weeks  
**Difficulty:** Intermediate Python  
**Prerequisites:** Basic Python, understanding of HTTP APIs

---

## Overview

This guide walks you through building the Protectron SDK from scratch. It's designed for someone with no prior SDK development experience.

**What you'll build:**
- A Python package installable via `pip install protectron`
- Automatic audit logging for EU AI Act compliance
- Human-in-the-Loop (HITL) approval workflows
- Framework integrations (LangChain, CrewAI)
- Emergency stop functionality

---

## 📋 Table of Contents (Part 1)

0. [Phase 0: Project Setup](#phase-0-project-setup-day-1)
1. [Phase 1: Core Foundation](#phase-1-core-foundation-days-2-4)
2. [Phase 2: Events System](#phase-2-events-system-days-5-7)
3. [Phase 3: Transport Layer](#phase-3-transport-layer-days-8-10)
4. [Phase 4: Resilience Features](#phase-4-resilience-features-days-11-13)
5. [Phase 5: Main Client](#phase-5-main-client-days-14-17)

See **Part 2** for:
- Phase 6: Framework Integrations
- Phase 7: HITL Support
- Phase 8: Testing & Quality
- Phase 9: Documentation
- Phase 10: CI/CD & Publishing

---

## Phase 0: Project Setup (Day 1)

### 0.1 Create the Repository

```bash
# Create new directory
mkdir protectron-sdk
cd protectron-sdk

# Initialize git
git init

# Create .gitignore
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
.env
.venv
env/
venv/
ENV/

# IDE
.idea/
.vscode/
*.swp
*.swo

# Testing
.pytest_cache/
.coverage
htmlcov/
.tox/
.nox/

# Build
*.manifest
*.spec

# Logs
*.log

# Local config
.env.local
secrets.yaml
EOF
```

### 0.2 Install Poetry & Initialize Project

```bash
# Install Poetry (if not installed)
curl -sSL https://install.python-poetry.org | python3 -

# Initialize project
poetry init
```

### 0.3 Create pyproject.toml

```toml
[tool.poetry]
name = "protectron"
version = "0.1.0"
description = "EU AI Act compliance SDK for AI agents"
authors = ["Your Name <your.email@example.com>"]
license = "MIT"
readme = "README.md"
homepage = "https://protectron.ai"
repository = "https://github.com/yourusername/protectron-sdk"
keywords = ["ai", "compliance", "eu-ai-act", "audit", "langchain"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
]
packages = [{include = "protectron"}]

[tool.poetry.dependencies]
python = "^3.9"
requests = "^2.31.0"
typing-extensions = "^4.9.0"

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-cov = "^4.1.0"
pytest-mock = "^3.12.0"
responses = "^0.24.0"
black = "^23.12.0"
isort = "^5.13.0"
mypy = "^1.8.0"
ruff = "^0.1.9"

[tool.poetry.group.integrations]
optional = true

[tool.poetry.group.integrations.dependencies]
langchain = "^0.1.0"
crewai = "^0.1.0"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"

[tool.black]
line-length = 88

[tool.isort]
profile = "black"

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-v --cov=protectron"
```

### 0.4 Create Directory Structure

```bash
# Create all directories
mkdir -p protectron/integrations
mkdir -p protectron/utils
mkdir -p tests/test_integrations
mkdir -p examples
mkdir -p docs
mkdir -p .github/workflows

# Create __init__.py files
touch protectron/__init__.py
touch protectron/integrations/__init__.py
touch protectron/utils/__init__.py
touch tests/__init__.py
touch tests/test_integrations/__init__.py
```

Final structure:
```
protectron-sdk/
├── protectron/
│   ├── __init__.py
│   ├── client.py          # Main ProtectronAgent class
│   ├── events.py          # Event types and builders
│   ├── transport.py       # HTTP transport
│   ├── buffer.py          # Offline event buffer
│   ├── config.py          # Configuration
│   ├── exceptions.py      # Custom exceptions
│   ├── hitl.py            # Human-in-the-Loop client
│   ├── context.py         # Trace context
│   ├── integrations/
│   │   ├── __init__.py
│   │   ├── langchain.py
│   │   └── crewai.py
│   └── utils/
│       ├── __init__.py
│       ├── ids.py         # ID generation
│       └── pii.py         # PII redaction
├── tests/
├── examples/
├── docs/
├── pyproject.toml
├── README.md
└── .gitignore
```

### 0.5 Install Dependencies

```bash
poetry install
```

### ✅ Phase 0 Checklist

- [ ] Repository created
- [ ] Git initialized
- [ ] Poetry configured
- [ ] Directory structure created
- [ ] Dependencies installed

---

## Phase 1: Core Foundation (Days 2-4)

### 1.1 Custom Exceptions (exceptions.py)

```python
"""Custom exceptions for the Protectron SDK."""


class ProtectronError(Exception):
    """Base exception for all Protectron errors."""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ConfigurationError(ProtectronError):
    """Raised when SDK configuration is invalid."""
    pass


class TransportError(ProtectronError):
    """Raised when HTTP transport fails."""
    pass


class AuthenticationError(ProtectronError):
    """Raised when API authentication fails."""
    pass


class RateLimitError(ProtectronError):
    """Raised when API rate limit is exceeded."""
    
    def __init__(self, message: str, retry_after: int = None):
        super().__init__(message)
        self.retry_after = retry_after


class ServerError(ProtectronError):
    """Raised when server returns 5xx error."""
    pass


class AgentStoppedError(ProtectronError):
    """Raised when agent has been emergency stopped."""
    pass


class HITLTimeoutError(ProtectronError):
    """Raised when HITL approval request times out."""
    pass


class ValidationError(ProtectronError):
    """Raised when event validation fails."""
    pass


class BufferFullError(ProtectronError):
    """Raised when event buffer is full."""
    pass
```

### 1.2 Configuration (config.py)

```python
"""Configuration management with validation."""
from dataclasses import dataclass, field
from typing import List, Optional
import os
import re


@dataclass
class ProtectronConfig:
    """SDK configuration with sensible defaults."""
    
    # Required
    api_key: str
    agent_id: str
    
    # API Settings
    base_url: str = "https://api.protectron.ai"
    environment: str = "production"
    
    # Buffering
    buffer_size: int = 1000
    flush_interval: float = 5.0
    batch_size: int = 100
    
    # Retry
    retry_attempts: int = 3
    retry_base_delay: float = 1.0
    timeout: float = 30.0
    
    # Privacy
    pii_redaction_enabled: bool = True
    
    # Compression
    compression_enabled: bool = True
    compression_threshold: int = 1024
    
    # Persistence
    persist_path: Optional[str] = None
    
    # Debug
    debug: bool = False
    sdk_version: str = "0.1.0"
    
    def __post_init__(self):
        self._validate()
    
    def _validate(self) -> None:
        """Validate configuration."""
        if not self.api_key:
            raise ValueError("api_key is required")
        
        if not re.match(r'^pk_(live|test)_[a-zA-Z0-9]{20,}$', self.api_key):
            raise ValueError(
                "api_key must be 'pk_live_xxx' or 'pk_test_xxx' format"
            )
        
        if not self.agent_id:
            raise ValueError("agent_id is required")
        
        if not re.match(r'^agt_[a-zA-Z0-9]{12,}$', self.agent_id):
            raise ValueError("agent_id must be 'agt_xxx' format")
        
        if self.environment not in ("production", "staging", "development"):
            raise ValueError("environment must be production/staging/development")
        
        if self.buffer_size < 0:
            raise ValueError("buffer_size must be non-negative")
        
        if self.batch_size <= 0 or self.batch_size > 500:
            raise ValueError("batch_size must be between 1 and 500")
    
    @classmethod
    def from_env(cls, **overrides) -> "ProtectronConfig":
        """Create config from environment variables."""
        config = {
            "api_key": os.environ.get("PROTECTRON_API_KEY", ""),
            "agent_id": os.environ.get("PROTECTRON_AGENT_ID", ""),
            "base_url": os.getenv("PROTECTRON_BASE_URL", "https://api.protectron.ai"),
            "environment": os.getenv("PROTECTRON_ENVIRONMENT", "production"),
            "debug": os.getenv("PROTECTRON_DEBUG", "").lower() == "true",
        }
        config.update(overrides)
        return cls(**config)
    
    @property
    def is_test_mode(self) -> bool:
        return self.api_key.startswith("pk_test_")
```

### 1.3 ID Generation (utils/ids.py)

```python
"""ID generation utilities."""
import secrets

CHARSET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def _generate_id(prefix: str, length: int = 16) -> str:
    """Generate random ID with prefix."""
    random_part = ''.join(secrets.choice(CHARSET) for _ in range(length))
    return f"{prefix}{random_part}"


def generate_event_id() -> str:
    """Generate event ID (evt_xxx)."""
    return _generate_id("evt_", 16)


def generate_trace_id() -> str:
    """Generate trace ID (trace_xxx)."""
    return _generate_id("trace_", 24)


def generate_span_id() -> str:
    """Generate span ID (span_xxx)."""
    return _generate_id("span_", 16)


def generate_session_id() -> str:
    """Generate session ID (sess_xxx)."""
    return _generate_id("sess_", 12)


def validate_id(id_value: str, prefix: str) -> bool:
    """Validate ID format."""
    if not id_value or not isinstance(id_value, str):
        return False
    if not id_value.startswith(prefix):
        return False
    suffix = id_value[len(prefix):]
    return len(suffix) >= 8 and all(c in CHARSET for c in suffix)
```

### 1.4 Test Foundation

Create `tests/test_config.py`:

```python
"""Tests for configuration."""
import pytest
from protectron.config import ProtectronConfig


class TestConfig:
    def test_valid_config(self):
        config = ProtectronConfig(
            api_key="pk_live_abcdefghijklmnopqrstuvwxyz",
            agent_id="agt_123456789012"
        )
        assert config.api_key.startswith("pk_live_")
    
    def test_invalid_api_key(self):
        with pytest.raises(ValueError):
            ProtectronConfig(api_key="invalid", agent_id="agt_123456789012")
    
    def test_test_api_key(self):
        config = ProtectronConfig(
            api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
            agent_id="agt_123456789012"
        )
        assert config.is_test_mode is True
```

### ✅ Phase 1 Checklist

- [ ] exceptions.py created
- [ ] config.py created
- [ ] utils/ids.py created
- [ ] Tests passing: `poetry run pytest tests/test_config.py`

---

## Phase 2: Events System (Days 5-7)

### 2.1 Event Types (events.py)

```python
"""Event types and builders for audit logging."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Dict, Any, List
import json

from .utils.ids import generate_event_id, generate_span_id


class EventType(str, Enum):
    """Supported event types."""
    AGENT_INVOKED = "agent_invoked"
    AGENT_COMPLETED = "agent_completed"
    AGENT_STOPPED = "agent_stopped"
    ACTION_STARTED = "action_started"
    ACTION_COMPLETED = "action_completed"
    DECISION_MADE = "decision"
    TOOL_CALL = "tool_call"
    LLM_CALL = "llm_call"
    HUMAN_OVERRIDE = "human_override"
    ESCALATION = "escalation"
    HITL_REQUESTED = "hitl_requested"
    HITL_APPROVED = "hitl_approved"
    HITL_REJECTED = "hitl_rejected"
    HITL_TIMEOUT = "hitl_timeout"
    AGENT_DELEGATION = "agent_delegation"
    ERROR = "error"


class EventStatus(str, Enum):
    """Event outcome status."""
    SUCCESS = "success"
    FAILURE = "failure"
    PENDING = "pending"
    CANCELLED = "cancelled"


@dataclass
class Event:
    """Audit event following OpenTelemetry conventions."""
    
    # Required
    event_type: EventType
    agent_id: str
    
    # Auto-generated
    event_id: str = field(default_factory=generate_event_id)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    span_id: str = field(default_factory=generate_span_id)
    
    # Tracing
    trace_id: Optional[str] = None
    parent_span_id: Optional[str] = None
    session_id: Optional[str] = None
    
    # Event details
    event_name: Optional[str] = None
    status: EventStatus = EventStatus.SUCCESS
    
    # Content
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
    
    # Error
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    environment: str = "production"
    sdk_version: str = "0.1.0"
    _pii_redacted: bool = field(default=False, repr=False)
    
    def __post_init__(self):
        if self.confidence is not None and not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        if self.duration_ms is not None and self.duration_ms < 0:
            raise ValueError("duration_ms must be non-negative")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to API payload format."""
        data = {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "agent_id": self.agent_id,
            "span_id": self.span_id,
            "status": self.status.value,
        }
        
        if self.trace_id:
            data["trace_id"] = self.trace_id
        if self.parent_span_id:
            data["parent_span_id"] = self.parent_span_id
        if self.session_id:
            data["session_id"] = self.session_id
        if self.event_name:
            data["event_name"] = self.event_name
        
        # Attributes (OpenTelemetry style)
        attributes = {"gen_ai.agent.id": self.agent_id}
        if self.event_name:
            attributes["gen_ai.operation.name"] = self.event_name
        if self.tool_name:
            attributes["gen_ai.tool.name"] = self.tool_name
        if self.model:
            attributes["gen_ai.request.model"] = self.model
        if self.provider:
            attributes["gen_ai.provider.name"] = self.provider
        if self.tokens_input is not None:
            attributes["gen_ai.usage.input_tokens"] = self.tokens_input
        if self.tokens_output is not None:
            attributes["gen_ai.usage.output_tokens"] = self.tokens_output
        data["attributes"] = attributes
        
        # Context
        context = {}
        if self.input_data:
            context["input"] = self.input_data
        if self.output_data:
            context["output"] = self.output_data
        if self.decision:
            context["decision"] = self.decision
        if self.confidence is not None:
            context["confidence"] = self.confidence
        if self.reasoning:
            context["reasoning"] = self.reasoning
        if self.alternatives:
            context["alternatives_considered"] = self.alternatives
        if context:
            data["context"] = context
        
        if self.duration_ms is not None:
            data["duration_ms"] = self.duration_ms
        
        if self.error_type:
            data["error"] = {
                "type": self.error_type,
                "message": self.error_message,
            }
            if self.stack_trace:
                data["error"]["stack_trace"] = self.stack_trace
        
        if self.override_by:
            data["override"] = {
                "by": self.override_by,
                "reason": self.override_reason,
            }
        
        if self.delegated_to_agent:
            data["delegation"] = {
                "to_agent": self.delegated_to_agent,
                "from_agent": self.delegated_from_agent,
            }
        
        data["metadata"] = {
            **self.metadata,
            "environment": self.environment,
            "sdk_version": self.sdk_version,
            "pii_redacted": self._pii_redacted,
        }
        
        return data
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), default=str)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Event":
        """Create Event from dictionary."""
        event_type = data.get("event_type")
        if isinstance(event_type, str):
            event_type = EventType(event_type)
        
        status = data.get("status", "success")
        if isinstance(status, str):
            status = EventStatus(status)
        
        timestamp = data.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        
        context = data.get("context", {})
        attributes = data.get("attributes", {})
        error = data.get("error", {})
        metadata = data.get("metadata", {})
        
        return cls(
            event_type=event_type,
            agent_id=data["agent_id"],
            event_id=data.get("event_id", generate_event_id()),
            timestamp=timestamp or datetime.now(timezone.utc),
            span_id=data.get("span_id", generate_span_id()),
            trace_id=data.get("trace_id"),
            parent_span_id=data.get("parent_span_id"),
            session_id=data.get("session_id"),
            event_name=data.get("event_name"),
            status=status,
            input_data=context.get("input"),
            output_data=context.get("output"),
            decision=context.get("decision"),
            confidence=context.get("confidence"),
            reasoning=context.get("reasoning"),
            alternatives=context.get("alternatives_considered"),
            tool_name=attributes.get("gen_ai.tool.name"),
            model=attributes.get("gen_ai.request.model"),
            provider=attributes.get("gen_ai.provider.name"),
            tokens_input=attributes.get("gen_ai.usage.input_tokens"),
            tokens_output=attributes.get("gen_ai.usage.output_tokens"),
            duration_ms=data.get("duration_ms"),
            error_type=error.get("type"),
            error_message=error.get("message"),
            stack_trace=error.get("stack_trace"),
            metadata={k: v for k, v in metadata.items() 
                     if k not in ("environment", "sdk_version", "pii_redacted")},
            environment=metadata.get("environment", "production"),
            sdk_version=metadata.get("sdk_version", "0.1.0"),
        )


class EventBuilder:
    """Fluent builder for events."""
    
    def __init__(self, event_type: EventType, agent_id: str):
        self._event_type = event_type
        self._agent_id = agent_id
        self._kwargs: Dict[str, Any] = {}
    
    def with_name(self, name: str) -> "EventBuilder":
        self._kwargs["event_name"] = name
        return self
    
    def with_trace(self, trace_id: str, parent_span_id: str = None) -> "EventBuilder":
        self._kwargs["trace_id"] = trace_id
        if parent_span_id:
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
    
    def with_decision(self, decision: str, confidence: float, reasoning: str,
                      alternatives: List[str] = None) -> "EventBuilder":
        self._kwargs["decision"] = decision
        self._kwargs["confidence"] = confidence
        self._kwargs["reasoning"] = reasoning
        if alternatives:
            self._kwargs["alternatives"] = alternatives
        return self
    
    def with_tool(self, name: str) -> "EventBuilder":
        self._kwargs["tool_name"] = name
        return self
    
    def with_llm(self, model: str, provider: str, 
                 tokens_in: int = None, tokens_out: int = None) -> "EventBuilder":
        self._kwargs["model"] = model
        self._kwargs["provider"] = provider
        if tokens_in:
            self._kwargs["tokens_input"] = tokens_in
        if tokens_out:
            self._kwargs["tokens_output"] = tokens_out
        return self
    
    def with_duration(self, ms: int) -> "EventBuilder":
        self._kwargs["duration_ms"] = ms
        return self
    
    def with_error(self, error_type: str, message: str, 
                   stack_trace: str = None) -> "EventBuilder":
        self._kwargs["status"] = EventStatus.FAILURE
        self._kwargs["error_type"] = error_type
        self._kwargs["error_message"] = message
        if stack_trace:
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

### ✅ Phase 2 Checklist

- [ ] events.py with Event dataclass
- [ ] EventType and EventStatus enums
- [ ] EventBuilder class
- [ ] to_dict() and from_dict() methods
- [ ] Tests passing

---

## Phase 3: Transport Layer (Days 8-10)

### 3.1 HTTP Transport (transport.py)

```python
"""HTTP transport with retry logic."""
import gzip
import json
import logging
import time
from typing import List, Dict, Any
from functools import wraps

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import ProtectronConfig
from .events import Event
from .exceptions import TransportError, AuthenticationError, RateLimitError, ServerError

logger = logging.getLogger("protectron.transport")


def with_retry(max_attempts=3, base_delay=1.0):
    """Decorator for retry with exponential backoff."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except (TransportError, ServerError) as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        delay = base_delay * (2 ** attempt)
                        logger.warning(f"Attempt {attempt + 1} failed, retrying in {delay}s")
                        time.sleep(delay)
                except (AuthenticationError, RateLimitError):
                    raise
            raise last_exception
        return wrapper
    return decorator


class Transport:
    """HTTP transport with retry and compression."""
    
    def __init__(self, config: ProtectronConfig):
        self.config = config
        self._session = self._create_session()
        self._closed = False
    
    def _create_session(self) -> requests.Session:
        session = requests.Session()
        
        adapter = HTTPAdapter(
            max_retries=Retry(total=0),
            pool_connections=10,
            pool_maxsize=10,
        )
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        
        session.headers.update({
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
            "User-Agent": f"protectron-sdk-python/{self.config.sdk_version}",
            "X-Agent-ID": self.config.agent_id,
        })
        
        return session
    
    def _compress(self, payload: str) -> tuple:
        body = payload.encode("utf-8")
        headers = {}
        
        if self.config.compression_enabled and len(body) > self.config.compression_threshold:
            body = gzip.compress(body)
            headers["Content-Encoding"] = "gzip"
        
        return body, headers
    
    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        if response.status_code == 200:
            return response.json() if response.content else {}
        
        try:
            error_data = response.json()
            error_msg = error_data.get("error", {}).get("message", response.text)
        except:
            error_msg = response.text
        
        if response.status_code == 401:
            raise AuthenticationError("Invalid API key")
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "60")
            raise RateLimitError(f"Rate limited, retry after {retry_after}s",
                               retry_after=int(retry_after) if retry_after.isdigit() else 60)
        if 500 <= response.status_code < 600:
            raise ServerError(f"Server error: {error_msg}")
        
        raise TransportError(f"Request failed: {error_msg}")
    
    @with_retry(max_attempts=3)
    def send_batch(self, events: List[Event]) -> bool:
        if not events or self._closed:
            return True
        
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/events/batch"
        payload = json.dumps({"events": [e.to_dict() for e in events]}, default=str)
        body, headers = self._compress(payload)
        
        try:
            response = self._session.post(url, data=body, headers=headers, 
                                         timeout=self.config.timeout)
            self._handle_response(response)
            logger.debug(f"Sent {len(events)} events")
            return True
        except requests.RequestException as e:
            raise TransportError(f"Network error: {e}") from e
    
    def get_agent_status(self) -> Dict[str, Any]:
        if self._closed:
            raise TransportError("Transport closed")
        
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/status"
        try:
            response = self._session.get(url, timeout=10)
            return self._handle_response(response)
        except requests.RequestException as e:
            raise TransportError(f"Failed to get status: {e}") from e
    
    def check_hitl_required(self, action: str, context: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/hitl/check"
        try:
            response = self._session.post(url, json={"action": action, "context": context}, timeout=10)
            return self._handle_response(response)
        except requests.RequestException as e:
            raise TransportError(f"HITL check failed: {e}") from e
    
    def request_hitl_approval(self, action: str, context: Dict[str, Any], 
                             timeout_seconds: int) -> Dict[str, Any]:
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/hitl/request"
        try:
            response = self._session.post(url, json={
                "action": action,
                "context": context,
                "timeout_seconds": timeout_seconds,
            }, timeout=10)
            return self._handle_response(response)
        except requests.RequestException as e:
            raise TransportError(f"HITL request failed: {e}") from e
    
    def poll_hitl_status(self, request_id: str) -> Dict[str, Any]:
        url = f"{self.config.base_url}/v1/agents/{self.config.agent_id}/hitl/{request_id}"
        try:
            response = self._session.get(url, timeout=10)
            return self._handle_response(response)
        except requests.RequestException as e:
            raise TransportError(f"HITL poll failed: {e}") from e
    
    def close(self):
        if not self._closed:
            self._session.close()
            self._closed = True
```

### ✅ Phase 3 Checklist

- [ ] transport.py created
- [ ] Retry with exponential backoff
- [ ] Response handling for all status codes
- [ ] Compression support
- [ ] HITL endpoints
- [ ] Tests passing

---

## Phase 4: Resilience Features (Days 11-13)

### 4.1 Event Buffer (buffer.py)

```python
"""Thread-safe event buffer with disk persistence."""
import json
import logging
import threading
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from .events import Event
from .exceptions import BufferFullError

logger = logging.getLogger("protectron.buffer")


class EventBuffer:
    """Thread-safe event buffer with persistence."""
    
    def __init__(self, max_size: int = 1000, persist_path: str = None,
                 overflow_strategy: str = "drop_oldest"):
        self._max_size = max_size
        self._overflow_strategy = overflow_strategy
        self._persist_path = Path(persist_path) if persist_path else None
        self._buffer: deque = deque()
        self._lock = threading.RLock()
        self._total_added = 0
        self._total_dropped = 0
        
        if self._persist_path and self._persist_path.exists():
            self._load_from_disk()
    
    def add(self, event: Event) -> bool:
        with self._lock:
            if len(self._buffer) >= self._max_size:
                if self._overflow_strategy == "drop_oldest":
                    self._buffer.popleft()
                    self._total_dropped += 1
                elif self._overflow_strategy == "drop_newest":
                    self._total_dropped += 1
                    return False
                elif self._overflow_strategy == "raise":
                    raise BufferFullError(f"Buffer full ({self._max_size})")
            
            self._buffer.append(event)
            self._total_added += 1
            return True
    
    def add_many(self, events: List[Event]) -> int:
        return sum(1 for e in events if self.add(e))
    
    def get_batch(self, size: int) -> List[Event]:
        with self._lock:
            batch = []
            for _ in range(min(size, len(self._buffer))):
                batch.append(self._buffer.popleft())
            return batch
    
    def return_batch(self, events: List[Event]) -> None:
        with self._lock:
            for event in reversed(events):
                self._buffer.appendleft(event)
    
    def peek(self, size: int) -> List[Event]:
        with self._lock:
            return list(self._buffer)[:size]
    
    def size(self) -> int:
        with self._lock:
            return len(self._buffer)
    
    def is_empty(self) -> bool:
        with self._lock:
            return len(self._buffer) == 0
    
    def is_full(self) -> bool:
        with self._lock:
            return len(self._buffer) >= self._max_size
    
    def clear(self) -> int:
        with self._lock:
            count = len(self._buffer)
            self._buffer.clear()
            return count
    
    def stats(self) -> dict:
        with self._lock:
            return {
                "current_size": len(self._buffer),
                "max_size": self._max_size,
                "total_added": self._total_added,
                "total_dropped": self._total_dropped,
                "utilization": len(self._buffer) / self._max_size if self._max_size > 0 else 0,
            }
    
    def persist_to_disk(self) -> int:
        if not self._persist_path:
            return 0
        
        with self._lock:
            if not self._buffer:
                if self._persist_path.exists():
                    self._persist_path.unlink()
                return 0
            
            events_data = [e.to_dict() for e in self._buffer]
        
        try:
            self._persist_path.parent.mkdir(parents=True, exist_ok=True)
            temp_path = self._persist_path.with_suffix(".tmp")
            with open(temp_path, "w") as f:
                json.dump({
                    "version": 1,
                    "persisted_at": datetime.now(timezone.utc).isoformat(),
                    "events": events_data,
                }, f)
            temp_path.replace(self._persist_path)
            return len(events_data)
        except Exception as e:
            logger.error(f"Failed to persist: {e}")
            return 0
    
    def _load_from_disk(self) -> int:
        try:
            with open(self._persist_path, "r") as f:
                data = json.load(f)
            
            loaded = 0
            for event_data in data.get("events", []):
                try:
                    event = Event.from_dict(event_data)
                    self._buffer.append(event)
                    loaded += 1
                except Exception as e:
                    logger.warning(f"Failed to load event: {e}")
            
            self._persist_path.unlink()
            logger.info(f"Loaded {loaded} persisted events")
            return loaded
        except Exception as e:
            logger.error(f"Failed to load persisted events: {e}")
            return 0
    
    def __len__(self) -> int:
        return self.size()
```

### 4.2 PII Redaction (utils/pii.py)

```python
"""PII detection and redaction."""
import re
import logging
from typing import Dict, Any, Set
from dataclasses import dataclass

logger = logging.getLogger("protectron.pii")


@dataclass
class RedactionResult:
    original_length: int
    redacted_length: int
    patterns_found: Set[str]
    redaction_count: int


class PIIRedactor:
    """Detects and redacts PII."""
    
    PATTERNS = {
        "email": re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', re.IGNORECASE),
        "phone": re.compile(r'(?:\+?1?[-.\s]?)?(?:\([0-9]{3}\)|[0-9]{3})[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}'),
        "ssn": re.compile(r'\b(?!000|666|9\d{2})\d{3}[-\s]?(?!00)\d{2}[-\s]?(?!0000)\d{4}\b'),
        "credit_card": re.compile(r'\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b'),
        "ip_address": re.compile(r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b'),
    }
    
    PLACEHOLDER = "[REDACTED:{type}]"
    
    def __init__(self, enabled_patterns: list = None):
        self._patterns = {}
        enabled = enabled_patterns or list(self.PATTERNS.keys())
        for name in enabled:
            if name in self.PATTERNS:
                self._patterns[name] = self.PATTERNS[name]
    
    def redact_string(self, text: str) -> tuple:
        if not text:
            return text, RedactionResult(0, 0, set(), 0)
        
        original_length = len(text)
        patterns_found: Set[str] = set()
        redaction_count = 0
        result = text
        
        for pattern_name, pattern in self._patterns.items():
            matches = pattern.findall(result)
            if matches:
                patterns_found.add(pattern_name)
                redaction_count += len(matches)
                placeholder = self.PLACEHOLDER.format(type=pattern_name.upper())
                result = pattern.sub(placeholder, result)
        
        return result, RedactionResult(original_length, len(result), patterns_found, redaction_count)
    
    def redact_dict(self, data: Dict[str, Any], max_depth: int = 10) -> Dict[str, Any]:
        return self._redact_value(data, 0, max_depth)
    
    def _redact_value(self, value: Any, depth: int, max_depth: int) -> Any:
        if depth > max_depth:
            return value
        
        if isinstance(value, str):
            redacted, _ = self.redact_string(value)
            return redacted
        
        if isinstance(value, dict):
            return {k: self._redact_value(v, depth + 1, max_depth) for k, v in value.items()}
        
        if isinstance(value, list):
            return [self._redact_value(item, depth + 1, max_depth) for item in value]
        
        return value
    
    def redact_event(self, event: "Event") -> "Event":
        from ..events import Event
        
        kwargs = {}
        
        if event.input_data:
            kwargs["input_data"] = self.redact_dict(event.input_data)
        if event.output_data:
            kwargs["output_data"] = self.redact_dict(event.output_data)
        if event.reasoning:
            kwargs["reasoning"], _ = self.redact_string(event.reasoning)
        if event.error_message:
            kwargs["error_message"], _ = self.redact_string(event.error_message)
        if event.metadata:
            kwargs["metadata"] = self.redact_dict(event.metadata)
        
        # Create new event with redacted data
        return Event(
            event_type=event.event_type,
            agent_id=event.agent_id,
            event_id=event.event_id,
            timestamp=event.timestamp,
            span_id=event.span_id,
            trace_id=event.trace_id,
            parent_span_id=event.parent_span_id,
            session_id=event.session_id,
            event_name=event.event_name,
            status=event.status,
            input_data=kwargs.get("input_data", event.input_data),
            output_data=kwargs.get("output_data", event.output_data),
            decision=event.decision,
            confidence=event.confidence,
            reasoning=kwargs.get("reasoning", event.reasoning),
            alternatives=event.alternatives,
            tool_name=event.tool_name,
            model=event.model,
            provider=event.provider,
            tokens_input=event.tokens_input,
            tokens_output=event.tokens_output,
            duration_ms=event.duration_ms,
            override_by=event.override_by,
            override_reason=event.override_reason,
            delegated_to_agent=event.delegated_to_agent,
            delegated_from_agent=event.delegated_from_agent,
            error_type=event.error_type,
            error_message=kwargs.get("error_message", event.error_message),
            stack_trace=event.stack_trace,
            metadata=kwargs.get("metadata", event.metadata),
            environment=event.environment,
            sdk_version=event.sdk_version,
            _pii_redacted=True,
        )
    
    def has_pii(self, text: str) -> bool:
        for pattern in self._patterns.values():
            if pattern.search(text):
                return True
        return False
```

### ✅ Phase 4 Checklist

- [ ] buffer.py with EventBuffer
- [ ] Overflow strategies
- [ ] Disk persistence
- [ ] utils/pii.py with PIIRedactor
- [ ] Thread safety verified
- [ ] Tests passing

---

## Phase 5: Main Client (Days 14-17)

Now create the main `ProtectronAgent` class in `client.py`. This brings together all components.

See the **SDK-SYSTEM-PROMPT.md** file for the complete `client.py` implementation, which includes:

- Session management
- Trace context
- All logging methods (log_action, log_decision, log_tool_call, etc.)
- HITL integration
- Emergency stop detection
- Background flush thread
- Graceful shutdown

Also create:
- `context.py` - Trace context management
- `hitl.py` - HITL client

### ✅ Phase 5 Checklist

- [ ] context.py with TraceContext
- [ ] hitl.py with HITLClient and HITLResponse
- [ ] client.py with ProtectronAgent
- [ ] All logging methods
- [ ] Session management
- [ ] Trace context manager
- [ ] Background flush thread
- [ ] Emergency stop detection
- [ ] Tests passing

---

## Continue to Part 2

See **SDK-IMPLEMENTATION-PHASES-PART2.md** for:

- Phase 6: Framework Integrations (LangChain, CrewAI)
- Phase 7: HITL Testing
- Phase 8: Testing & Quality (pytest, coverage, linting)
- Phase 9: Documentation & Examples
- Phase 10: CI/CD & Publishing to PyPI
