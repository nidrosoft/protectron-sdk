"""Example of using Protectron with CrewAI."""

from protectron import ProtectronAgent

# Note: This example requires crewai to be installed
# pip install crewai

def main():
    """Demonstrate CrewAI integration."""
    # Initialize Protectron
    protectron = ProtectronAgent(
        api_key="pk_test_abcdefghijklmnopqrstuvwxyz",
        agent_id="agt_123456789012",
        environment="development",
        debug=True,
    )

    try:
        # Import the CrewAI integration
        from protectron.integrations.crewai import ProtectronCrewAI, with_protectron

        # Create the integration
        integration = ProtectronCrewAI(
            protectron,
            log_task_inputs=True,
            log_task_outputs=True,
            log_tool_inputs=True,
            log_tool_outputs=True,
        )

        print("CrewAI integration created successfully!")
        print(f"Integration will log to agent: {protectron._agent_id}")

        # Example usage with CrewAI (requires OpenAI API key):
        #
        # from crewai import Agent, Task, Crew
        #
        # researcher = Agent(
        #     role="Researcher",
        #     goal="Research topics thoroughly",
        #     backstory="Expert researcher with attention to detail",
        # )
        #
        # writer = Agent(
        #     role="Writer",
        #     goal="Write clear and engaging content",
        #     backstory="Experienced technical writer",
        # )
        #
        # research_task = Task(
        #     description="Research the EU AI Act",
        #     agent=researcher,
        # )
        #
        # writing_task = Task(
        #     description="Write a summary of the research",
        #     agent=writer,
        # )
        #
        # crew = Crew(
        #     agents=[researcher, writer],
        #     tasks=[research_task, writing_task],
        # )
        #
        # # Wrap the crew with Protectron logging
        # wrapped_crew = integration.wrap_crew(crew)
        #
        # # Run the crew - all actions will be logged
        # result = wrapped_crew.kickoff()
        # print(result)

        # Simulate some events for demonstration
        protectron.start_session()

        with protectron.trace("crewai_demo"):
            # Simulate crew start
            protectron.log_action(
                action="crew_start:research_crew",
                status="started",
                details={"agent_count": 2, "task_count": 2},
            )

            # Simulate researcher agent
            protectron.log_action(
                action="task_start",
                status="started",
                details={"description": "Research the EU AI Act"},
            )

            protectron.log_tool_call(
                tool_name="web_search",
                input_data={"query": "EU AI Act requirements"},
                output_data={"results": ["Article 12", "Article 14"]},
                duration_ms=500,
                metadata={"agent": "Researcher"},
            )

            protectron.log_action(
                action="task_complete",
                status="completed",
                details={"result": "Research completed"},
                duration_ms=2000,
            )

            # Simulate delegation
            protectron.log_delegation(
                to_agent_id="agt_writer123456",
                task="Write summary based on research",
                context={"research_results": ["Article 12", "Article 14"]},
            )

            # Simulate writer agent
            protectron.log_action(
                action="task_start",
                status="started",
                details={"description": "Write a summary"},
            )

            protectron.log_llm_call(
                model="gpt-4",
                provider="openai",
                prompt="Write a summary of EU AI Act...",
                response="The EU AI Act requires...",
                tokens_input=500,
                tokens_output=200,
                duration_ms=3000,
            )

            protectron.log_action(
                action="task_complete",
                status="completed",
                details={"result": "Summary written"},
                duration_ms=4000,
            )

            # Simulate crew completion
            protectron.log_action(
                action="crew_complete:research_crew",
                status="completed",
                details={"result": "Crew finished successfully"},
                duration_ms=10000,
            )

        protectron.end_session()

        print("\nDemo events logged successfully!")
        print(f"Buffer stats: {protectron.buffer_stats()}")

    except ImportError as e:
        print(f"CrewAI not installed: {e}")
        print("Install with: pip install crewai")

    finally:
        protectron.close()


if __name__ == "__main__":
    main()
