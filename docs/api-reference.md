# API Reference

Complete API documentation for the Protectron SDK.

## ProtectronAgent

The main client class for interacting with the Protectron platform.

### Constructor

```python
ProtectronAgent(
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
    persist_path: Optional[str] = None,
)
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `api_key` | str | Required | Your Protectron API key |
| `agent_id` | str | Required | Your agent ID |
| `base_url` | str | `https://api.protectron.ai` | API endpoint |
| `environment` | str | `production` | Environment name |
| `buffer_size` | int | `1000` | Max events to buffer |
| `flush_interval` | float | `5.0` | Seconds between flushes |
| `batch_size` | int | `100` | Events per batch |
| `retry_attempts` | int | `3` | Retries before buffering |
| `pii_redaction` | bool | `True` | Enable PII redaction |
| `debug` | bool | `False` | Enable debug logging |
| `persist_path` | str | `None` | Path for buffer persistence |

---

### Session Methods

#### `start_session(session_id: Optional[str] = None) -> str`

Start a new session.

```python
session_id = agent.start_session()
# or with custom ID
session_id = agent.start_session("sess_custom123")
```

#### `end_session() -> None`

End the current session and flush events.

```python
agent.end_session()
```

#### `session_id -> Optional[str]`

Property to get the current session ID.

---

### Tracing Methods

#### `trace(name: str, trace_id: Optional[str] = None, metadata: Optional[Dict] = None)`

Context manager for tracing a complete operation.

```python
with agent.trace("handle_request") as ctx:
    # ctx.trace_id is available
    agent.log_action("step1", status="completed")
```

---

### Logging Methods

#### `log_action(action, *, status, details, duration_ms, tokens_used, metadata) -> str`

Log an action taken by the agent.

```python
event_id = agent.log_action(
    "process_refund",
    status="completed",  # "completed", "failed", "pending"
    details={"amount": 100},
    duration_ms=150,
)
```

#### `log_decision(decision, *, confidence, reasoning, alternatives, context, metadata) -> str`

Log a decision with reasoning (Article 12 compliance).

```python
event_id = agent.log_decision(
    "approve_refund",
    confidence=0.95,
    reasoning="Amount within limits",
    alternatives=["deny", "escalate"],
    context={"customer_tier": "gold"},
)
```

#### `log_tool_call(tool_name, *, input_data, output_data, duration_ms, success, error, metadata) -> str`

Log a tool or API call.

```python
event_id = agent.log_tool_call(
    "search_database",
    input_data={"query": "orders"},
    output_data={"count": 10},
    duration_ms=50,
    success=True,
)
```

#### `log_llm_call(model, provider, *, prompt, response, tokens_input, tokens_output, duration_ms, metadata) -> str`

Log an LLM API call.

```python
event_id = agent.log_llm_call(
    model="gpt-4",
    provider="openai",
    prompt="Summarize...",
    response="Summary...",
    tokens_input=100,
    tokens_output=50,
    duration_ms=1500,
)
```

#### `log_error(error_type, message, *, stack_trace, context, metadata) -> str`

Log an error.

```python
event_id = agent.log_error(
    error_type="ValueError",
    message="Invalid input",
    stack_trace=traceback.format_exc(),
)
```

#### `log_delegation(to_agent_id, task, *, context, metadata) -> str`

Log delegation to another agent.

```python
event_id = agent.log_delegation(
    to_agent_id="agt_other123",
    task="Process subtask",
    context={"data": "value"},
)
```

#### `log_human_override(action, original_decision, override_decision, *, reviewer, reason, metadata) -> str`

Log a human override of an agent decision.

```python
event_id = agent.log_human_override(
    action="approve_refund",
    original_decision="deny",
    override_decision="approve",
    reviewer="admin@example.com",
    reason="Customer is VIP",
)
```

---

### HITL Methods

#### `check_hitl(action: str, context: Dict) -> bool`

Check if an action requires human approval.

```python
if agent.check_hitl("delete_account", {"user_id": "123"}):
    # Approval required
    pass
```

#### `request_approval(action, context, *, timeout_seconds, block) -> HITLResponse`

Request human approval for an action.

```python
approval = agent.request_approval(
    "delete_account",
    context={"user_id": "123"},
    timeout_seconds=3600,
    block=True,  # Wait for response
)

if approval.approved:
    # Proceed
    pass
elif approval.rejected:
    # Handle rejection
    print(approval.reason)
```

---

### Lifecycle Methods

#### `is_stopped() -> bool`

Check if the agent has been emergency stopped.

```python
if agent.is_stopped():
    # Stop all operations
    pass
```

#### `flush() -> int`

Manually flush buffered events.

```python
count = agent.flush()
print(f"Flushed {count} events")
```

#### `close() -> None`

Gracefully shutdown the SDK.

```python
agent.close()
```

#### `buffer_stats() -> Dict`

Get buffer statistics.

```python
stats = agent.buffer_stats()
# {'current_size': 5, 'max_size': 1000, 'total_added': 100, ...}
```

---

## Decorators

### `@trace(agent, name, *, metadata)`

Decorator to trace a function.

```python
@trace(agent, "my_operation")
def my_function():
    pass
```

### `@log_action(agent, action_name, *, log_args, log_result, metadata)`

Decorator to log function as an action.

```python
@log_action(agent, "process", log_args=True, log_result=True)
def process(data):
    return result
```

### `@log_tool(agent, tool_name, *, log_input, log_output, metadata)`

Decorator to log function as a tool call.

```python
@log_tool(agent, "search")
def search(query):
    return results
```

### `@log_decision(agent, decision_name, *, confidence_extractor, reasoning_extractor, alternatives, metadata)`

Decorator to log function result as a decision.

```python
@log_decision(agent, "evaluate")
def evaluate(data):
    return {"decision": "approve", "confidence": 0.9, "reasoning": "..."}
```

### `@require_hitl(agent, action_name, *, timeout_seconds, on_reject, context_builder)`

Decorator that requires HITL approval before execution.

```python
@require_hitl(agent, "delete_account", timeout_seconds=300)
def delete_account(user_id):
    # Only executes if approved
    pass
```

---

## Exceptions

| Exception | Description |
|-----------|-------------|
| `ProtectronError` | Base exception |
| `ConfigurationError` | Invalid configuration |
| `TransportError` | HTTP transport failure |
| `AuthenticationError` | Invalid API key |
| `RateLimitError` | Rate limit exceeded |
| `ServerError` | Server error (5xx) |
| `AgentStoppedError` | Agent has been stopped |
| `HITLTimeoutError` | HITL approval timed out |
| `ValidationError` | Event validation failed |
| `BufferFullError` | Buffer is full |
