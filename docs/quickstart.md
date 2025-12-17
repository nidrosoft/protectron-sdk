# Quickstart Guide

Get started with the Protectron SDK in under 5 minutes.

## Installation

```bash
pip install protectron
```

## Basic Setup

```python
from protectron import ProtectronAgent

# Initialize the SDK
agent = ProtectronAgent(
    api_key="pk_live_your_api_key",
    agent_id="agt_your_agent_id",
)

# Log an action
agent.log_action("process_request", status="completed")

# Always close when done
agent.close()
```

## Using Context Manager

```python
with ProtectronAgent(api_key="...", agent_id="...") as agent:
    agent.log_action("my_action", status="completed")
# Automatically flushed and closed
```

## Logging Decisions (Article 12 Compliance)

```python
agent.log_decision(
    decision="approve_refund",
    confidence=0.95,
    reasoning="Amount within policy limits and customer has good history",
    alternatives=["deny", "escalate_to_manager"],
)
```

## Logging Tool Calls

```python
agent.log_tool_call(
    tool_name="search_database",
    input_data={"query": "customer orders"},
    output_data={"results": [...]},
    duration_ms=150,
    success=True,
)
```

## Logging LLM Calls

```python
agent.log_llm_call(
    model="gpt-4",
    provider="openai",
    prompt="Summarize this document...",
    response="The document discusses...",
    tokens_input=500,
    tokens_output=200,
    duration_ms=2000,
)
```

## Using Tracing

Group related events with a trace:

```python
with agent.trace("handle_customer_request") as ctx:
    # All events in this block share the same trace_id
    agent.log_tool_call("lookup_customer", ...)
    agent.log_decision("approve_request", ...)
    agent.log_action("send_confirmation", ...)
```

## Using Decorators

```python
from protectron import ProtectronAgent, log_action, log_tool, trace

agent = ProtectronAgent(api_key="...", agent_id="...")

@trace(agent, "process_order")
def process_order(order_id: str):
    # All logging within this function shares the same trace
    return handle_order(order_id)

@log_tool(agent, "search_inventory")
def search_inventory(product_id: str) -> dict:
    # Automatically logs input, output, duration, success/failure
    return {"available": True, "quantity": 10}

@log_action(agent, "send_notification", log_result=True)
def send_notification(user_id: str, message: str):
    # Automatically logs the action with result
    return {"sent": True}
```

## Human-in-the-Loop (Article 14 Compliance)

```python
# Check if action requires approval
if agent.check_hitl("high_risk_action", {"amount": 10000}):
    # Request approval (blocks until response)
    approval = agent.request_approval(
        "high_risk_action",
        context={"amount": 10000, "customer": "VIP"},
        timeout_seconds=3600,
    )
    
    if approval.approved:
        # Proceed with action
        execute_action()
    else:
        # Handle rejection
        handle_rejection(approval.reason)
```

## Emergency Stop (Article 14 Compliance)

```python
while not agent.is_stopped():
    # Continue processing
    process_next_item()

# Agent was stopped - exit gracefully
cleanup_and_exit()
```

## Environment Variables

Configure via environment variables:

```bash
export PROTECTRON_API_KEY=pk_live_xxx
export PROTECTRON_AGENT_ID=agt_xxx
export PROTECTRON_ENVIRONMENT=production
```

Then initialize without parameters:

```python
from protectron import ProtectronConfig, ProtectronAgent

config = ProtectronConfig.from_env()
agent = ProtectronAgent(
    api_key=config.api_key,
    agent_id=config.agent_id,
)
```

## Next Steps

- [API Reference](api-reference.md) - Full API documentation
- [LangChain Integration](integrations/langchain.md) - Use with LangChain
- [CrewAI Integration](integrations/crewai.md) - Use with CrewAI
- [HITL Guide](advanced/hitl.md) - Human-in-the-Loop workflows
