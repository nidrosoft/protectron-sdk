# LangChain Integration

Automatically capture audit events from LangChain agents, chains, and tools.

## Installation

```bash
pip install protectron langchain-core
```

## Quick Start

```python
from protectron import ProtectronAgent
from protectron.integrations.langchain import ProtectronCallbackHandler
from langchain_openai import ChatOpenAI

# Initialize Protectron
protectron = ProtectronAgent(
    api_key="pk_live_xxx",
    agent_id="agt_xxx",
)

# Create callback handler
handler = ProtectronCallbackHandler(protectron)

# Use with LangChain
llm = ChatOpenAI(model="gpt-4", callbacks=[handler])
response = llm.invoke("Hello, world!")

protectron.close()
```

## What Gets Logged

The callback handler automatically captures:

| Event | What's Logged |
|-------|---------------|
| **LLM Calls** | Model, provider, tokens, duration, prompt/response |
| **Tool Calls** | Tool name, inputs, outputs, duration, success/failure |
| **Chain Execution** | Chain name, inputs, outputs, duration |
| **Agent Actions** | Tool selection decisions |
| **Errors** | Error type, message, stack trace |
| **Retriever Calls** | Document count, duration |

## Configuration Options

```python
handler = ProtectronCallbackHandler(
    protectron,
    log_prompts=True,       # Log LLM prompts (default: True)
    log_responses=True,     # Log LLM responses (default: True)
    log_tool_inputs=True,   # Log tool inputs (default: True)
    log_tool_outputs=True,  # Log tool outputs (default: True)
)
```

### Privacy Mode

For sensitive data, disable prompt/response logging:

```python
handler = ProtectronCallbackHandler(
    protectron,
    log_prompts=False,
    log_responses=False,
)
```

## With Agents

```python
from langchain.agents import create_react_agent, AgentExecutor
from langchain.tools import Tool

# Create tools
tools = [
    Tool(
        name="search",
        func=lambda q: f"Results for: {q}",
        description="Search for information",
    ),
]

# Create agent with callback
agent = create_react_agent(llm, tools, prompt)
executor = AgentExecutor(
    agent=agent,
    tools=tools,
    callbacks=[handler],
)

# Run - all events are logged
result = executor.invoke({"input": "What is the weather?"})
```

## With Chains

```python
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate

prompt = PromptTemplate.from_template("Tell me about {topic}")
chain = LLMChain(llm=llm, prompt=prompt, callbacks=[handler])

result = chain.invoke({"topic": "EU AI Act"})
```

## With RAG

```python
from langchain.vectorstores import Chroma
from langchain.chains import RetrievalQA

retriever = vectorstore.as_retriever()
qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    retriever=retriever,
    callbacks=[handler],
)

result = qa_chain.invoke("What are the compliance requirements?")
```

## Combining with Tracing

Use Protectron's trace context for grouped events:

```python
with protectron.trace("customer_support_session"):
    # All LangChain events within this block share the trace_id
    result = executor.invoke({"input": user_query})
```

## Error Handling

Errors are automatically logged:

```python
try:
    result = chain.invoke({"input": "test"})
except Exception as e:
    # Error already logged by callback handler
    # Additional handling if needed
    pass
```

## Best Practices

1. **Use one handler per agent** - Create a new handler for each Protectron agent
2. **Enable PII redaction** - Keep `pii_redaction=True` on the Protectron agent
3. **Use tracing** - Wrap related operations in `protectron.trace()`
4. **Close properly** - Always call `protectron.close()` when done
