# CrewAI Integration

Automatically capture audit events from CrewAI crews, agents, and tasks.

## Installation

```bash
pip install protectron crewai
```

## Quick Start

```python
from protectron import ProtectronAgent
from protectron.integrations.crewai import ProtectronCrewAI
from crewai import Agent, Task, Crew

# Initialize Protectron
protectron = ProtectronAgent(
    api_key="pk_live_xxx",
    agent_id="agt_xxx",
)

# Create integration
integration = ProtectronCrewAI(protectron)

# Create your crew
researcher = Agent(role="Researcher", goal="Research topics", backstory="...")
writer = Agent(role="Writer", goal="Write content", backstory="...")

research_task = Task(description="Research the topic", agent=researcher)
writing_task = Task(description="Write the article", agent=writer)

crew = Crew(agents=[researcher, writer], tasks=[research_task, writing_task])

# Wrap the crew
wrapped_crew = integration.wrap_crew(crew)

# Run - all events are logged
result = wrapped_crew.kickoff()

protectron.close()
```

## What Gets Logged

| Event | What's Logged |
|-------|---------------|
| **Crew Start/End** | Agent count, task count, duration, result |
| **Task Execution** | Description, result, duration |
| **Tool Usage** | Tool name, inputs, outputs, duration |
| **Errors** | Error type, message, stack trace |
| **Delegations** | From/to agents, task description |

## Configuration Options

```python
integration = ProtectronCrewAI(
    protectron,
    log_task_inputs=True,   # Log task inputs (default: True)
    log_task_outputs=True,  # Log task outputs (default: True)
    log_tool_inputs=True,   # Log tool inputs (default: True)
    log_tool_outputs=True,  # Log tool outputs (default: True)
)
```

## Wrapping Components

### Wrap Entire Crew

```python
wrapped_crew = integration.wrap_crew(crew)
result = wrapped_crew.kickoff()
```

### Wrap Individual Agents

```python
wrapped_agent = integration.wrap_agent(my_agent)
```

### Wrap Individual Tasks

```python
wrapped_task = integration.wrap_task(my_task)
```

### Wrap Tools

```python
wrapped_tool = integration.wrap_tool(my_tool, agent_name="researcher")
```

## Using the Decorator

For simpler use cases, use the `@with_protectron` decorator:

```python
from protectron.integrations.crewai import with_protectron

@with_protectron(protectron)
def run_my_crew():
    crew = Crew(agents=[...], tasks=[...])
    return crew.kickoff()

result = run_my_crew()
```

## Logging Delegations

Manually log delegations between agents:

```python
integration.log_delegation(
    from_agent="researcher",
    to_agent="writer",
    task_description="Write the final report",
    context={"research_data": data},
)
```

## Combining with Tracing

```python
with protectron.trace("content_creation_workflow"):
    result = wrapped_crew.kickoff()
```

## With Custom Tools

```python
from crewai.tools import BaseTool

class MyTool(BaseTool):
    name = "my_tool"
    description = "Does something useful"
    
    def _run(self, input: str) -> str:
        return f"Result for {input}"

# Wrap the tool
my_tool = MyTool()
wrapped_tool = integration.wrap_tool(my_tool, agent_name="my_agent")

# Use in agent
agent = Agent(
    role="Worker",
    tools=[wrapped_tool],
    ...
)
```

## Best Practices

1. **Wrap at crew level** - Use `wrap_crew()` for comprehensive logging
2. **Use meaningful names** - Set descriptive `role` on agents and `description` on tasks
3. **Enable PII redaction** - Keep `pii_redaction=True` on the Protectron agent
4. **Use tracing** - Wrap crew execution in `protectron.trace()`
5. **Close properly** - Always call `protectron.close()` when done
