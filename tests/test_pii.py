"""Tests for PII redaction."""

import pytest

from protectron.events import Event, EventType
from protectron.utils.pii import PIIRedactor, RedactionResult


class TestPIIRedactor:
    """Tests for PIIRedactor class."""

    def test_redact_email(self):
        """Test redacting email addresses."""
        redactor = PIIRedactor()
        text = "Contact me at john.doe@example.com for more info"
        redacted, result = redactor.redact_string(text)

        assert "[REDACTED:EMAIL]" in redacted
        assert "john.doe@example.com" not in redacted
        assert "email" in result.patterns_found
        assert result.redaction_count == 1

    def test_redact_phone(self):
        """Test redacting phone numbers."""
        redactor = PIIRedactor()
        text = "Call me at 555-123-4567 or (555) 987-6543"
        redacted, result = redactor.redact_string(text)

        assert "[REDACTED:PHONE]" in redacted
        assert "555-123-4567" not in redacted
        assert "phone" in result.patterns_found
        assert result.redaction_count == 2

    def test_redact_ssn(self):
        """Test redacting SSN."""
        redactor = PIIRedactor()
        text = "SSN: 123-45-6789"
        redacted, result = redactor.redact_string(text)

        assert "[REDACTED:SSN]" in redacted
        assert "123-45-6789" not in redacted
        assert "ssn" in result.patterns_found

    def test_redact_credit_card(self):
        """Test redacting credit card numbers."""
        redactor = PIIRedactor()
        text = "Card: 4111111111111111"
        redacted, result = redactor.redact_string(text)

        assert "[REDACTED:CREDIT_CARD]" in redacted
        assert "4111111111111111" not in redacted
        assert "credit_card" in result.patterns_found

    def test_redact_ip_address(self):
        """Test redacting IP addresses."""
        redactor = PIIRedactor()
        text = "User IP: 192.168.1.100"
        redacted, result = redactor.redact_string(text)

        assert "[REDACTED:IP_ADDRESS]" in redacted
        assert "192.168.1.100" not in redacted
        assert "ip_address" in result.patterns_found

    def test_redact_multiple_pii(self):
        """Test redacting multiple PII types."""
        redactor = PIIRedactor()
        text = "Email: test@example.com, Phone: 555-123-4567"
        redacted, result = redactor.redact_string(text)

        assert "[REDACTED:EMAIL]" in redacted
        assert "[REDACTED:PHONE]" in redacted
        assert len(result.patterns_found) == 2
        assert result.redaction_count == 2

    def test_no_pii(self):
        """Test text without PII."""
        redactor = PIIRedactor()
        text = "This is a normal message without any PII"
        redacted, result = redactor.redact_string(text)

        assert redacted == text
        assert len(result.patterns_found) == 0
        assert result.redaction_count == 0

    def test_empty_string(self):
        """Test empty string."""
        redactor = PIIRedactor()
        redacted, result = redactor.redact_string("")

        assert redacted == ""
        assert result.original_length == 0

    def test_redact_dict(self):
        """Test redacting PII from dictionary."""
        redactor = PIIRedactor()
        data = {
            "name": "John Doe",
            "email": "john@example.com",
            "nested": {
                "phone": "555-123-4567",
            },
        }
        redacted = redactor.redact_dict(data)

        assert "[REDACTED:EMAIL]" in redacted["email"]
        assert "[REDACTED:PHONE]" in redacted["nested"]["phone"]
        assert redacted["name"] == "John Doe"

    def test_redact_dict_with_list(self):
        """Test redacting PII from dictionary with lists."""
        redactor = PIIRedactor()
        data = {
            "emails": ["a@example.com", "b@example.com"],
        }
        redacted = redactor.redact_dict(data)

        assert all("[REDACTED:EMAIL]" in email for email in redacted["emails"])

    def test_redact_dict_max_depth(self):
        """Test max depth limit for dictionary redaction."""
        redactor = PIIRedactor()
        deep_data = {"level1": {"level2": {"level3": "test@example.com"}}}
        redacted = redactor.redact_dict(deep_data, max_depth=1)

        assert redacted["level1"]["level2"]["level3"] == "test@example.com"

    def test_enabled_patterns(self):
        """Test enabling specific patterns only."""
        redactor = PIIRedactor(enabled_patterns=["email"])
        text = "Email: test@example.com, Phone: 555-123-4567"
        redacted, result = redactor.redact_string(text)

        assert "[REDACTED:EMAIL]" in redacted
        assert "555-123-4567" in redacted
        assert redactor.enabled_patterns == ["email"]

    def test_has_pii(self):
        """Test has_pii detection."""
        redactor = PIIRedactor()

        assert redactor.has_pii("test@example.com") is True
        assert redactor.has_pii("555-123-4567") is True
        assert redactor.has_pii("No PII here") is False

    def test_detect_pii(self):
        """Test detecting PII without redacting."""
        redactor = PIIRedactor()
        text = "Email: test@example.com, Phone: 555-123-4567"
        found = redactor.detect_pii(text)

        assert "email" in found
        assert "phone" in found
        assert "test@example.com" in found["email"]

    def test_redact_event(self, valid_agent_id):
        """Test redacting PII from an event."""
        redactor = PIIRedactor()
        event = Event(
            event_type=EventType.ACTION_COMPLETED,
            agent_id=valid_agent_id,
            input_data={"email": "user@example.com"},
            output_data={"phone": "555-123-4567"},
            reasoning="Contacted user@example.com",
            metadata={"ip": "192.168.1.1"},
        )

        redacted_event = redactor.redact_event(event)

        assert redacted_event._pii_redacted is True
        assert "[REDACTED:EMAIL]" in str(redacted_event.input_data)
        assert "[REDACTED:PHONE]" in str(redacted_event.output_data)
        assert "[REDACTED:EMAIL]" in redacted_event.reasoning
        assert "[REDACTED:IP_ADDRESS]" in str(redacted_event.metadata)

    def test_redact_event_preserves_fields(self, valid_agent_id):
        """Test that redaction preserves non-PII fields."""
        redactor = PIIRedactor()
        event = Event(
            event_type=EventType.DECISION_MADE,
            agent_id=valid_agent_id,
            event_name="test_decision",
            decision="approve",
            confidence=0.95,
            duration_ms=100,
        )

        redacted_event = redactor.redact_event(event)

        assert redacted_event.event_type == event.event_type
        assert redacted_event.agent_id == event.agent_id
        assert redacted_event.event_name == event.event_name
        assert redacted_event.decision == event.decision
        assert redacted_event.confidence == event.confidence
        assert redacted_event.duration_ms == event.duration_ms


class TestRedactionResult:
    """Tests for RedactionResult dataclass."""

    def test_redaction_result_fields(self):
        """Test RedactionResult fields."""
        result = RedactionResult(
            original_length=100,
            redacted_length=120,
            patterns_found={"email", "phone"},
            redaction_count=2,
        )

        assert result.original_length == 100
        assert result.redacted_length == 120
        assert result.patterns_found == {"email", "phone"}
        assert result.redaction_count == 2
