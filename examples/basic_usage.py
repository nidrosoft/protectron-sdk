"""Basic usage example for Protectron SDK."""

from protectron import ProtectronAgent


def main():
    """Demonstrate basic SDK usage."""
    # Initialize the agent
    # In production, use environment variables for credentials
    agent = ProtectronAgent(
        api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
        agent_id="agt_123456789012",
        environment="development",
        debug=True,
    )

    try:
        # Start a session to group related events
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
