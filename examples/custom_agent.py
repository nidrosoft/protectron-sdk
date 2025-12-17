"""Example of using Protectron with a custom AI agent."""

import time
from typing import Any, Dict, List

from protectron import ProtectronAgent


class CustomAIAgent:
    """A simple custom AI agent with Protectron integration."""

    def __init__(self, protectron: ProtectronAgent):
        self.protectron = protectron
        self.tools = {
            "search": self._search,
            "calculate": self._calculate,
            "send_email": self._send_email,
        }

    def _search(self, query: str) -> Dict[str, Any]:
        """Simulate a search tool."""
        time.sleep(0.1)
        return {"results": [f"Result for: {query}"], "count": 1}

    def _calculate(self, expression: str) -> Dict[str, Any]:
        """Simulate a calculation tool."""
        try:
            result = eval(expression)
            return {"result": result, "success": True}
        except Exception as e:
            return {"error": str(e), "success": False}

    def _send_email(self, to: str, subject: str, body: str) -> Dict[str, Any]:
        """Simulate sending an email."""
        time.sleep(0.05)
        return {"sent": True, "message_id": "msg_123"}

    def call_tool(self, tool_name: str, **kwargs: Any) -> Dict[str, Any]:
        """Call a tool and log the call."""
        if tool_name not in self.tools:
            self.protectron.log_error(
                error_type="ToolNotFoundError",
                message=f"Tool '{tool_name}' not found",
            )
            raise ValueError(f"Unknown tool: {tool_name}")

        start_time = time.time()
        try:
            result = self.tools[tool_name](**kwargs)
            duration_ms = int((time.time() - start_time) * 1000)

            self.protectron.log_tool_call(
                tool_name=tool_name,
                input_data=kwargs,
                output_data=result,
                duration_ms=duration_ms,
                success=True,
            )
            return result

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            self.protectron.log_tool_call(
                tool_name=tool_name,
                input_data=kwargs,
                duration_ms=duration_ms,
                success=False,
                error=str(e),
            )
            raise

    def make_decision(
        self,
        decision: str,
        confidence: float,
        reasoning: str,
        alternatives: List[str],
    ) -> str:
        """Make and log a decision."""
        self.protectron.log_decision(
            decision=decision,
            confidence=confidence,
            reasoning=reasoning,
            alternatives=alternatives,
        )
        return decision

    def run(self, task: str) -> Dict[str, Any]:
        """Run the agent on a task."""
        with self.protectron.trace(f"run_task:{task}"):
            # Simulate agent workflow
            search_result = self.call_tool("search", query=task)

            decision = self.make_decision(
                decision="process_results",
                confidence=0.85,
                reasoning="Search returned relevant results",
                alternatives=["request_clarification", "escalate"],
            )

            calc_result = self.call_tool("calculate", expression="2 + 2")

            self.protectron.log_action(
                action="complete_task",
                status="completed",
                details={
                    "task": task,
                    "decision": decision,
                    "results_count": search_result.get("count", 0),
                },
            )

            return {
                "status": "completed",
                "search": search_result,
                "calculation": calc_result,
            }


def main():
    """Run the custom agent example."""
    protectron = ProtectronAgent(
        api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
        agent_id="agt_123456789012",
        environment="development",
        debug=True,
    )

    try:
        agent = CustomAIAgent(protectron)
        protectron.start_session()

        result = agent.run("Find information about EU AI Act compliance")
        print(f"Task completed: {result}")

        protectron.end_session()

    finally:
        protectron.close()


if __name__ == "__main__":
    main()
