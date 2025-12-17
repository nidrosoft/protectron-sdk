# Human-in-the-Loop (HITL) Guide

Implement human oversight for high-risk AI agent actions as required by EU AI Act Article 14.

## Overview

HITL allows you to:
- **Check** if an action requires human approval
- **Request** approval before executing sensitive actions
- **Block** or **continue** based on the approval response
- **Log** all approval decisions for compliance

## Basic Usage

### Check if Approval is Required

```python
from protectron import ProtectronAgent

agent = ProtectronAgent(api_key="...", agent_id="...")

# Check if action requires approval
if agent.check_hitl("delete_account", {"user_id": "123"}):
    print("Human approval required!")
else:
    print("No approval needed, proceed")
```

### Request Approval (Blocking)

```python
# This blocks until approved, rejected, or timeout
approval = agent.request_approval(
    action="delete_account",
    context={
        "user_id": "123",
        "email": "user@example.com",
        "reason": "User requested deletion",
    },
    timeout_seconds=3600,  # 1 hour
    block=True,
)

if approval.approved:
    print(f"Approved by {approval.reviewer}")
    delete_account("123")
elif approval.rejected:
    print(f"Rejected: {approval.reason}")
    notify_user("Your request was denied")
elif approval.timed_out:
    print("No response received, escalating...")
    escalate_to_manager()
```

### Request Approval (Non-Blocking)

```python
# Returns immediately with pending status
approval = agent.request_approval(
    action="large_transaction",
    context={"amount": 50000},
    timeout_seconds=3600,
    block=False,
)

# Store request_id for later checking
request_id = approval.request_id

# ... do other work ...

# Check status later
from protectron.hitl import HITLClient
hitl = HITLClient(agent._transport, agent._agent_id)
status = hitl.get_status(request_id)

if status.is_final:
    if status.approved:
        process_transaction()
```

## Using the Decorator

```python
from protectron import ProtectronAgent, require_hitl

agent = ProtectronAgent(api_key="...", agent_id="...")

@require_hitl(agent, "delete_user_data", timeout_seconds=300)
def delete_user_data(user_id: str):
    """This function only executes if approved."""
    # Deletion logic here
    return {"deleted": True}

# Will block for approval before executing
try:
    result = delete_user_data("user_123")
except PermissionError as e:
    print(f"Approval denied: {e}")
```

### Custom Rejection Handler

```python
def handle_rejection(user_id: str):
    """Called when approval is rejected."""
    notify_user(user_id, "Your request was denied")
    return {"status": "rejected"}

@require_hitl(
    agent,
    "delete_user_data",
    timeout_seconds=300,
    on_reject=handle_rejection,
)
def delete_user_data(user_id: str):
    return {"deleted": True}
```

### Custom Context Builder

```python
def build_context(user_id: str, reason: str):
    """Build rich context for the reviewer."""
    user = get_user(user_id)
    return {
        "user_id": user_id,
        "user_email": user.email,
        "account_age_days": user.account_age,
        "reason": reason,
        "risk_score": calculate_risk(user),
    }

@require_hitl(
    agent,
    "delete_user_data",
    context_builder=build_context,
)
def delete_user_data(user_id: str, reason: str):
    return {"deleted": True}
```

## HITLResponse Properties

```python
approval = agent.request_approval(...)

# Status checks
approval.approved    # True if approved
approval.rejected    # True if rejected
approval.timed_out   # True if timed out
approval.pending     # True if still pending
approval.is_final    # True if not pending

# Details
approval.status      # "approved", "rejected", "timeout", "pending"
approval.request_id  # Unique request ID
approval.reviewer    # Email/ID of reviewer (if approved/rejected)
approval.reason      # Reason for decision
approval.metadata    # Additional metadata
```

## Configuring HITL Rules

HITL rules are configured in the Protectron dashboard. Common rule types:

| Rule Type | Description |
|-----------|-------------|
| **Amount Threshold** | Require approval for transactions over $X |
| **Action Type** | Always require approval for specific actions |
| **Risk Score** | Require approval when risk score exceeds threshold |
| **Time-based** | Require approval outside business hours |
| **User Type** | Require approval for actions on VIP users |

## Best Practices

### 1. Provide Rich Context

```python
# Good - provides context for decision
agent.request_approval(
    action="refund",
    context={
        "amount": 500,
        "customer_id": "cust_123",
        "customer_tier": "gold",
        "order_id": "ord_456",
        "reason": "Product defective",
        "previous_refunds": 2,
        "account_age_days": 365,
    },
)

# Bad - insufficient context
agent.request_approval(
    action="refund",
    context={"amount": 500},
)
```

### 2. Set Appropriate Timeouts

```python
# Critical action - short timeout, escalate if no response
approval = agent.request_approval(
    action="emergency_shutdown",
    context={...},
    timeout_seconds=300,  # 5 minutes
)

# Non-urgent action - longer timeout
approval = agent.request_approval(
    action="quarterly_report",
    context={...},
    timeout_seconds=86400,  # 24 hours
)
```

### 3. Handle All Outcomes

```python
approval = agent.request_approval(...)

if approval.approved:
    execute_action()
    agent.log_action("action_executed", status="completed")
elif approval.rejected:
    agent.log_action("action_rejected", status="cancelled")
    notify_requester(approval.reason)
elif approval.timed_out:
    agent.log_action("action_timeout", status="pending")
    escalate_or_retry()
```

### 4. Log Everything

All HITL events are automatically logged:
- `HITL_REQUESTED` - When approval is requested
- `HITL_APPROVED` - When approved
- `HITL_REJECTED` - When rejected
- `HITL_TIMEOUT` - When timed out

## Emergency Stop

Check if the agent has been emergency stopped:

```python
while True:
    if agent.is_stopped():
        print("Agent stopped by administrator")
        cleanup_and_exit()
        break
    
    process_next_item()
```

This checks the agent's lifecycle status on the server and respects emergency stop commands from the Protectron dashboard.
