# PII Redaction Guide

Automatically detect and redact Personally Identifiable Information (PII) from audit logs.

## Overview

The Protectron SDK automatically redacts PII from logged events to help with privacy compliance (GDPR, CCPA, etc.). This is enabled by default.

## Supported PII Types

| Type | Pattern | Example |
|------|---------|---------|
| **Email** | Standard email format | `john@example.com` → `[REDACTED:EMAIL]` |
| **Phone** | US phone numbers | `555-123-4567` → `[REDACTED:PHONE]` |
| **SSN** | Social Security Numbers | `123-45-6789` → `[REDACTED:SSN]` |
| **Credit Card** | Visa, Mastercard, Amex, Discover | `4111111111111111` → `[REDACTED:CREDIT_CARD]` |
| **IP Address** | IPv4 addresses | `192.168.1.100` → `[REDACTED:IP_ADDRESS]` |

## Configuration

### Enable/Disable Redaction

```python
from protectron import ProtectronAgent

# PII redaction enabled (default)
agent = ProtectronAgent(
    api_key="...",
    agent_id="...",
    pii_redaction=True,  # Default
)

# PII redaction disabled
agent = ProtectronAgent(
    api_key="...",
    agent_id="...",
    pii_redaction=False,
)
```

## How It Works

PII is redacted from:
- `input_data` in events
- `output_data` in events
- `reasoning` in decision events
- `error_message` in error events
- `metadata` in all events

### Example

```python
# Original log call
agent.log_tool_call(
    tool_name="send_email",
    input_data={
        "to": "john.doe@example.com",
        "subject": "Your order",
        "body": "Call us at 555-123-4567",
    },
)

# What gets logged (with PII redaction)
{
    "tool_name": "send_email",
    "input_data": {
        "to": "[REDACTED:EMAIL]",
        "subject": "Your order",
        "body": "Call us at [REDACTED:PHONE]",
    },
}
```

## Using PIIRedactor Directly

```python
from protectron.utils.pii import PIIRedactor

redactor = PIIRedactor()

# Redact a string
text = "Contact john@example.com or call 555-123-4567"
redacted, result = redactor.redact_string(text)
print(redacted)
# "Contact [REDACTED:EMAIL] or call [REDACTED:PHONE]"

print(result.patterns_found)  # {'email', 'phone'}
print(result.redaction_count)  # 2
```

### Redact a Dictionary

```python
data = {
    "user": {
        "email": "john@example.com",
        "phone": "555-123-4567",
    },
    "message": "Your IP is 192.168.1.1",
}

redacted = redactor.redact_dict(data)
# {
#     "user": {
#         "email": "[REDACTED:EMAIL]",
#         "phone": "[REDACTED:PHONE]",
#     },
#     "message": "Your IP is [REDACTED:IP_ADDRESS]",
# }
```

### Check for PII

```python
# Check if text contains PII
has_pii = redactor.has_pii("Contact john@example.com")
print(has_pii)  # True

# Detect and list PII
found = redactor.detect_pii("Email: john@example.com, Phone: 555-123-4567")
print(found)
# {'email': ['john@example.com'], 'phone': ['555-123-4567']}
```

## Custom Patterns

Enable only specific patterns:

```python
from protectron.utils.pii import PIIRedactor

# Only redact emails and credit cards
redactor = PIIRedactor(enabled_patterns=["email", "credit_card"])

text = "Email: john@example.com, Phone: 555-123-4567"
redacted, _ = redactor.redact_string(text)
print(redacted)
# "Email: [REDACTED:EMAIL], Phone: 555-123-4567"
# (phone not redacted because pattern not enabled)
```

Available patterns:
- `email`
- `phone`
- `ssn`
- `credit_card`
- `ip_address`

## Best Practices

### 1. Keep Redaction Enabled

```python
# Always use PII redaction in production
agent = ProtectronAgent(
    api_key="...",
    agent_id="...",
    pii_redaction=True,
)
```

### 2. Test Your Patterns

```python
# Verify PII is being detected
from protectron.utils.pii import PIIRedactor

redactor = PIIRedactor()
test_data = "Customer email: test@example.com"

if redactor.has_pii(test_data):
    print("PII detected and will be redacted")
```

### 3. Don't Log Unnecessary PII

```python
# Bad - logging full customer record
agent.log_action(
    "process_order",
    details=customer_record,  # Contains PII
)

# Good - log only what's needed
agent.log_action(
    "process_order",
    details={
        "order_id": order.id,
        "amount": order.amount,
        "status": "completed",
    },
)
```

### 4. Review Redacted Logs

Periodically review your logs to ensure:
- PII is being properly redacted
- No new PII patterns are slipping through
- Redaction isn't removing important non-PII data

## Limitations

- **Custom PII patterns**: Currently limited to built-in patterns
- **Non-US formats**: Phone/SSN patterns are US-focused
- **Context-aware detection**: Simple regex-based, not ML-based
- **Nested depth**: Default max depth of 10 for nested structures

For custom PII patterns or advanced detection, contact support@protectron.ai.
