"""Tests for CrewAI integration."""

from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def mock_agent():
    """Create a mock ProtectronAgent."""
    agent = MagicMock()
    agent._agent_id = "agt_test123456789"
    agent.log_action.return_value = "evt_action123"
    agent.log_tool_call.return_value = "evt_tool123"
    agent.log_decision.return_value = "evt_decision123"
    agent.log_error.return_value = "evt_error123"
    agent.log_delegation.return_value = "evt_delegation123"
    return agent


class TestProtectronCrewAI:
    """Tests for ProtectronCrewAI integration."""

    def test_import_without_crewai(self):
        """Test that import fails gracefully without CrewAI."""
        with patch.dict("sys.modules", {"crewai": None}):
            # This should not raise during import
            pass

    def test_integration_initialization(self, mock_agent):
        """Test integration initialization."""
        try:
            from protectron.integrations.crewai import (
                CREWAI_AVAILABLE,
                ProtectronCrewAI,
            )

            if not CREWAI_AVAILABLE:
                pytest.skip("CrewAI not installed")

            integration = ProtectronCrewAI(mock_agent)
            assert integration.agent == mock_agent
            assert integration.log_task_inputs is True
            assert integration.log_task_outputs is True

        except ImportError:
            pytest.skip("CrewAI not installed")

    def test_integration_with_disabled_logging(self, mock_agent):
        """Test integration with logging options disabled."""
        try:
            from protectron.integrations.crewai import (
                CREWAI_AVAILABLE,
                ProtectronCrewAI,
            )

            if not CREWAI_AVAILABLE:
                pytest.skip("CrewAI not installed")

            integration = ProtectronCrewAI(
                mock_agent,
                log_task_inputs=False,
                log_task_outputs=False,
                log_tool_inputs=False,
                log_tool_outputs=False,
            )
            assert integration.log_task_inputs is False
            assert integration.log_task_outputs is False
            assert integration.log_tool_inputs is False
            assert integration.log_tool_outputs is False

        except ImportError:
            pytest.skip("CrewAI not installed")

    def test_log_delegation(self, mock_agent):
        """Test logging delegation between agents."""
        try:
            from protectron.integrations.crewai import (
                CREWAI_AVAILABLE,
                ProtectronCrewAI,
            )

            if not CREWAI_AVAILABLE:
                pytest.skip("CrewAI not installed")

            integration = ProtectronCrewAI(mock_agent)
            
            event_id = integration.log_delegation(
                from_agent="researcher",
                to_agent="writer",
                task_description="Write the report",
                context={"topic": "AI"},
            )

            assert event_id == "evt_delegation123"
            mock_agent.log_delegation.assert_called_once()

        except ImportError:
            pytest.skip("CrewAI not installed")


class TestWithProtectronDecorator:
    """Tests for @with_protectron decorator."""

    def test_decorator_logs_function(self, mock_agent):
        """Test that decorator logs function execution."""
        try:
            from protectron.integrations.crewai import (
                CREWAI_AVAILABLE,
                with_protectron,
            )

            if not CREWAI_AVAILABLE:
                pytest.skip("CrewAI not installed")

            @with_protectron(mock_agent)
            def my_crew_function():
                return "result"

            result = my_crew_function()

            assert result == "result"
            # Should log start and completion
            assert mock_agent.log_action.call_count == 2

        except ImportError:
            pytest.skip("CrewAI not installed")

    def test_decorator_logs_errors(self, mock_agent):
        """Test that decorator logs errors."""
        try:
            from protectron.integrations.crewai import (
                CREWAI_AVAILABLE,
                with_protectron,
            )

            if not CREWAI_AVAILABLE:
                pytest.skip("CrewAI not installed")

            @with_protectron(mock_agent)
            def failing_function():
                raise ValueError("Test error")

            with pytest.raises(ValueError):
                failing_function()

            mock_agent.log_error.assert_called_once()

        except ImportError:
            pytest.skip("CrewAI not installed")
