"""Example of using Protectron with multi-agent systems."""

from protectron import ProtectronAgent, log_action, log_tool, trace


def main():
    """Demonstrate multi-agent logging with decorators."""
    # Initialize Protectron
    protectron = ProtectronAgent(
        api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
        agent_id="agt_123456789012",
        environment="development",
        debug=True,
    )

    try:
        # Define agent functions with decorators
        @log_action(protectron, "coordinator_process", log_args=True, log_result=True)
        def coordinator_agent(task: str) -> dict:
            """Coordinator agent that delegates to specialists."""
            # Analyze task and decide on delegation
            protectron.log_decision(
                decision="delegate_to_researcher",
                confidence=0.9,
                reasoning="Task requires research before action",
                alternatives=["handle_directly", "delegate_to_writer"],
            )

            # Delegate to researcher
            research_result = researcher_agent(task)

            # Delegate to writer with research results
            final_result = writer_agent(research_result)

            return {"status": "completed", "result": final_result}

        @trace(protectron, "researcher_work")
        @log_action(protectron, "researcher_process")
        def researcher_agent(topic: str) -> dict:
            """Researcher agent that gathers information."""
            # Log delegation received
            protectron.log_action(
                action="delegation_received",
                status="started",
                details={"from": "coordinator", "topic": topic},
            )

            # Simulate research tools
            search_result = search_database(topic)
            web_result = search_web(topic)

            return {
                "topic": topic,
                "database_results": search_result,
                "web_results": web_result,
            }

        @trace(protectron, "writer_work")
        @log_action(protectron, "writer_process")
        def writer_agent(research: dict) -> str:
            """Writer agent that creates content."""
            # Log delegation received
            protectron.log_action(
                action="delegation_received",
                status="started",
                details={"from": "coordinator", "research_items": len(research)},
            )

            # Simulate LLM call for writing
            protectron.log_llm_call(
                model="gpt-4",
                provider="openai",
                prompt=f"Write about: {research['topic']}",
                response="Generated content...",
                tokens_input=100,
                tokens_output=500,
                duration_ms=2000,
            )

            return f"Article about {research['topic']}"

        @log_tool(protectron, "search_database")
        def search_database(query: str) -> list:
            """Search internal database."""
            return [{"id": 1, "title": f"DB result for {query}"}]

        @log_tool(protectron, "search_web")
        def search_web(query: str) -> list:
            """Search the web."""
            return [{"url": "https://example.com", "title": f"Web result for {query}"}]

        # Run the multi-agent workflow
        protectron.start_session()

        with protectron.trace("multi_agent_workflow"):
            result = coordinator_agent("EU AI Act compliance requirements")
            print(f"Workflow result: {result}")

        protectron.end_session()

        print("\nMulti-agent workflow completed!")
        print(f"Buffer stats: {protectron.buffer_stats()}")

    finally:
        protectron.close()


if __name__ == "__main__":
    main()
