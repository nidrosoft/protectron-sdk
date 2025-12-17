"""Tests for HITL (Human-in-the-Loop) module."""

from unittest.mock import MagicMock, patch
import time

import pytest

from protectron.hitl import HITLClient, HITLResponse
from protectron.exceptions import HITLTimeoutError, TransportError


@pytest.fixture
def mock_transport():
    """Create a mock transport."""
    transport = MagicMock()
    transport.check_hitl_required.return_value = {"required": False}
    transport.request_hitl_approval.return_value = {"request_id": "req_test123"}
    transport.poll_hitl_status.return_value = {"status": "approved", "reviewer": "admin@test.com"}
    return transport


@pytest.fixture
def hitl_client(mock_transport):
    """Create a HITL client with mock transport."""
    return HITLClient(mock_transport, "agt_test123456789")


class TestHITLResponse:
    """Tests for HITLResponse dataclass."""

    def test_approved_response(self):
        """Test approved response properties."""
        response = HITLResponse(
            status="approved",
            request_id="req_123",
            reviewer="admin@test.com",
            reason="Looks good",
        )
        assert response.approved is True
        assert response.rejected is False
        assert response.timed_out is False
        assert response.pending is False
        assert response.is_final is True

    def test_rejected_response(self):
        """Test rejected response properties."""
        response = HITLResponse(
            status="rejected",
            request_id="req_123",
            reviewer="admin@test.com",
            reason="Not allowed",
        )
        assert response.approved is False
        assert response.rejected is True
        assert response.timed_out is False
        assert response.pending is False
        assert response.is_final is True

    def test_timeout_response(self):
        """Test timeout response properties."""
        response = HITLResponse(
            status="timeout",
            request_id="req_123",
        )
        assert response.approved is False
        assert response.rejected is False
        assert response.timed_out is True
        assert response.pending is False
        assert response.is_final is True

    def test_pending_response(self):
        """Test pending response properties."""
        response = HITLResponse(
            status="pending",
            request_id="req_123",
        )
        assert response.approved is False
        assert response.rejected is False
        assert response.timed_out is False
        assert response.pending is True
        assert response.is_final is False


class TestHITLClient:
    """Tests for HITLClient class."""

    def test_check_required_false(self, hitl_client, mock_transport):
        """Test check_required when not required."""
        mock_transport.check_hitl_required.return_value = {"required": False}
        
        result = hitl_client.check_required("action", {"context": "data"})
        
        assert result is False
        mock_transport.check_hitl_required.assert_called_once_with(
            "action", {"context": "data"}
        )

    def test_check_required_true(self, hitl_client, mock_transport):
        """Test check_required when required."""
        mock_transport.check_hitl_required.return_value = {
            "required": True,
            "rule_id": "rule_123",
        }
        
        result = hitl_client.check_required("high_risk_action", {"amount": 1000})
        
        assert result is True

    def test_check_required_transport_error(self, hitl_client, mock_transport):
        """Test check_required defaults to False on transport error."""
        mock_transport.check_hitl_required.side_effect = TransportError("Network error")
        
        result = hitl_client.check_required("action", {})
        
        assert result is False

    def test_request_approval_non_blocking(self, hitl_client, mock_transport):
        """Test non-blocking approval request."""
        mock_transport.request_hitl_approval.return_value = {"request_id": "req_abc123"}
        
        response = hitl_client.request_approval(
            action="delete_account",
            context={"user_id": "123"},
            timeout_seconds=300,
            block=False,
        )
        
        assert response.status == "pending"
        assert response.request_id == "req_abc123"
        mock_transport.poll_hitl_status.assert_not_called()

    def test_request_approval_blocking_approved(self, hitl_client, mock_transport):
        """Test blocking approval request that gets approved."""
        mock_transport.request_hitl_approval.return_value = {"request_id": "req_abc123"}
        mock_transport.poll_hitl_status.return_value = {
            "status": "approved",
            "reviewer": "admin@test.com",
            "reason": "Approved",
        }
        
        response = hitl_client.request_approval(
            action="delete_account",
            context={"user_id": "123"},
            timeout_seconds=300,
            block=True,
            poll_interval=0.01,
        )
        
        assert response.approved is True
        assert response.reviewer == "admin@test.com"

    def test_request_approval_blocking_rejected(self, hitl_client, mock_transport):
        """Test blocking approval request that gets rejected."""
        mock_transport.request_hitl_approval.return_value = {"request_id": "req_abc123"}
        mock_transport.poll_hitl_status.return_value = {
            "status": "rejected",
            "reviewer": "admin@test.com",
            "reason": "Not allowed",
        }
        
        response = hitl_client.request_approval(
            action="delete_account",
            context={"user_id": "123"},
            timeout_seconds=300,
            block=True,
            poll_interval=0.01,
        )
        
        assert response.rejected is True
        assert response.reason == "Not allowed"

    def test_request_approval_timeout(self, hitl_client, mock_transport):
        """Test blocking approval request that times out."""
        mock_transport.request_hitl_approval.return_value = {"request_id": "req_abc123"}
        mock_transport.poll_hitl_status.return_value = {"status": "pending"}
        
        with pytest.raises((HITLTimeoutError, TransportError)):
            hitl_client.request_approval(
                action="delete_account",
                context={"user_id": "123"},
                timeout_seconds=0.05,
                block=True,
                poll_interval=0.01,
            )

    def test_request_approval_no_request_id(self, hitl_client, mock_transport):
        """Test approval request with missing request_id."""
        mock_transport.request_hitl_approval.return_value = {}
        
        with pytest.raises(TransportError, match="No request_id"):
            hitl_client.request_approval(
                action="action",
                context={},
                block=False,
            )

    def test_get_status(self, hitl_client, mock_transport):
        """Test getting status of a request."""
        mock_transport.poll_hitl_status.return_value = {
            "status": "approved",
            "reviewer": "admin@test.com",
            "reason": "OK",
            "metadata": {"extra": "data"},
        }
        
        response = hitl_client.get_status("req_abc123")
        
        assert response.status == "approved"
        assert response.request_id == "req_abc123"
        assert response.reviewer == "admin@test.com"
        assert response.metadata == {"extra": "data"}

    def test_cancel_request(self, hitl_client):
        """Test cancelling a request."""
        result = hitl_client.cancel_request("req_abc123")
        assert result is True
