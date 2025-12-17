"""Example showing Human-in-the-Loop (HITL) functionality."""

from protectron import ProtectronAgent


def process_refund(amount: float) -> bool:
    """Simulate processing a refund."""
    print(f"Processing refund of ${amount}")
    return True


def notify_customer(reason: str) -> None:
    """Simulate notifying customer."""
    print(f"Notifying customer: {reason}")


def main():
    """Demonstrate HITL functionality."""
    agent = ProtectronAgent(
        api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
        agent_id="agt_123456789012",
        environment="development",
    )

    try:
        refund_amount = 500.0
        context = {
            "amount": refund_amount,
            "customer_id": "cust_12345",
            "order_id": "ord_67890",
            "reason": "Customer request",
        }

        # Check if this refund requires human approval
        if agent.check_hitl("process_refund", context):
            print("This refund requires human approval...")

            # Request approval (this will block until approved/rejected/timeout)
            approval = agent.request_approval(
                "process_refund",
                context=context,
                timeout_seconds=300,  # 5 minutes
            )

            if approval.approved:
                print(f"Approved by {approval.reviewer}")
                process_refund(refund_amount)
            else:
                print(f"Rejected: {approval.reason}")
                notify_customer(approval.reason or "Request denied")

        else:
            # No approval needed
            print("No approval required, processing...")
            process_refund(refund_amount)

    finally:
        agent.close()


if __name__ == "__main__":
    main()
