"""Example of using Protectron with LangChain."""

from protectron import ProtectronAgent

# Note: This example requires langchain-core to be installed
# pip install langchain-core langchain-openai

def main():
    """Demonstrate LangChain integration."""
    # Initialize Protectron
    protectron = ProtectronAgent(
        api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
        agent_id="agt_123456789012",
        environment="development",
        debug=True,
    )

    try:
        # Import the callback handler
        from protectron.integrations.langchain import ProtectronCallbackHandler

        # Create the callback handler
        handler = ProtectronCallbackHandler(
            protectron,
            log_prompts=True,
            log_responses=True,
            log_tool_inputs=True,
            log_tool_outputs=True,
        )

        print("LangChain callback handler created successfully!")
        print(f"Handler will log to agent: {protectron._agent_id}")

        # Example usage with LangChain (requires OpenAI API key):
        #
        # from langchain_openai import ChatOpenAI
        # from langchain.agents import create_react_agent, AgentExecutor
        # from langchain.tools import Tool
        #
        # llm = ChatOpenAI(model="gpt-4", callbacks=[handler])
        #
        # tools = [
        #     Tool(
        #         name="search",
        #         func=lambda q: f"Search results for: {q}",
        #         description="Search for information",
        #     )
        # ]
        #
        # agent = create_react_agent(llm, tools, prompt)
        # executor = AgentExecutor(agent=agent, tools=tools, callbacks=[handler])
        #
        # result = executor.invoke({"input": "What is the weather today?"})
        # print(result)

        # Simulate some events for demonstration
        protectron.start_session()

        with protectron.trace("langchain_demo"):
            protectron.log_llm_call(
                model="gpt-4",
                provider="openai",
                prompt="What is the capital of France?",
                response="The capital of France is Paris.",
                tokens_input=10,
                tokens_output=8,
                duration_ms=1500,
            )

            protectron.log_tool_call(
                tool_name="search",
                input_data={"query": "Paris weather"},
                output_data={"result": "Sunny, 22°C"},
                duration_ms=200,
            )

            protectron.log_decision(
                decision="provide_answer",
                confidence=0.95,
                reasoning="Found relevant information from search",
                alternatives=["ask_clarification", "escalate"],
            )

        protectron.end_session()

        print("\nDemo events logged successfully!")
        print(f"Buffer stats: {protectron.buffer_stats()}")

    except ImportError as e:
        print(f"LangChain not installed: {e}")
        print("Install with: pip install langchain-core")

    finally:
        protectron.close()


if __name__ == "__main__":
    main()
