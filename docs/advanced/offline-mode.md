# Offline Mode & Resilience

The Protectron SDK is designed to be resilient to network issues and never block your application.

## How It Works

1. **Events are buffered locally** before being sent to the server
2. **Background thread** flushes events periodically
3. **Automatic retry** with exponential backoff on failures
4. **Disk persistence** (optional) survives application restarts

## Buffer Configuration

```python
from protectron import ProtectronAgent

agent = ProtectronAgent(
    api_key="...",
    agent_id="...",
    buffer_size=1000,       # Max events to buffer (default: 1000)
    flush_interval=5.0,     # Seconds between flushes (default: 5.0)
    batch_size=100,         # Events per batch request (default: 100)
    retry_attempts=3,       # Retries before buffering (default: 3)
)
```

## Disk Persistence

Enable disk persistence to survive application restarts:

```python
agent = ProtectronAgent(
    api_key="...",
    agent_id="...",
    persist_path="/var/lib/protectron/buffer.json",
)
```

When enabled:
- Buffer is saved to disk on shutdown
- Buffer is loaded from disk on startup
- Unsent events are preserved across restarts

## Buffer Overflow Strategies

The SDK supports three overflow strategies when the buffer is full:

### Drop Oldest (Default)

```python
from protectron.buffer import EventBuffer

buffer = EventBuffer(
    max_size=1000,
    overflow_strategy="drop_oldest",  # Default
)
```

Drops the oldest events to make room for new ones.

### Drop Newest

```python
buffer = EventBuffer(
    max_size=1000,
    overflow_strategy="drop_newest",
)
```

Rejects new events when buffer is full.

### Raise Exception

```python
buffer = EventBuffer(
    max_size=1000,
    overflow_strategy="raise",
)
```

Raises `BufferFullError` when buffer is full.

## Monitoring Buffer Status

```python
# Get buffer statistics
stats = agent.buffer_stats()
print(stats)
# {
#     'current_size': 50,
#     'max_size': 1000,
#     'total_added': 1500,
#     'total_dropped': 0,
#     'utilization': 0.05,
#     'overflow_strategy': 'drop_oldest',
# }

# Check if buffer is getting full
if stats['utilization'] > 0.8:
    print("Warning: Buffer is 80% full!")
```

## Manual Flush

Force a flush at any time:

```python
# Flush all buffered events
count = agent.flush()
print(f"Flushed {count} events")
```

## Graceful Shutdown

Always close the agent properly:

```python
# Option 1: Explicit close
agent.close()

# Option 2: Context manager (recommended)
with ProtectronAgent(...) as agent:
    # ... your code ...
# Automatically flushed and closed
```

On close:
1. Background flush thread is stopped
2. Remaining events are flushed
3. Buffer is persisted to disk (if configured)
4. Connections are closed

## Retry Logic

The SDK uses exponential backoff for retries:

```
Attempt 1: Immediate
Attempt 2: Wait 1 second
Attempt 3: Wait 2 seconds
Attempt 4: Wait 4 seconds
...
```

After all retries fail, events are kept in the buffer for the next flush cycle.

### Non-Retryable Errors

Some errors are not retried:
- **401 Unauthorized**: Invalid API key
- **429 Rate Limited**: Wait for `Retry-After` header

## Best Practices

### 1. Use Appropriate Buffer Size

```python
# High-volume agent: larger buffer
agent = ProtectronAgent(
    ...,
    buffer_size=10000,
    batch_size=500,
)

# Low-volume agent: smaller buffer
agent = ProtectronAgent(
    ...,
    buffer_size=100,
    batch_size=50,
)
```

### 2. Enable Persistence for Critical Agents

```python
agent = ProtectronAgent(
    ...,
    persist_path="/var/lib/protectron/agent_buffer.json",
)
```

### 3. Monitor Buffer Health

```python
import logging

# Enable debug logging to see buffer activity
logging.basicConfig(level=logging.DEBUG)

# Or check stats periodically
def health_check():
    stats = agent.buffer_stats()
    if stats['utilization'] > 0.9:
        logging.warning(f"Buffer nearly full: {stats}")
```

### 4. Handle Shutdown Signals

```python
import signal
import sys

def shutdown_handler(signum, frame):
    print("Shutting down...")
    agent.close()
    sys.exit(0)

signal.signal(signal.SIGTERM, shutdown_handler)
signal.signal(signal.SIGINT, shutdown_handler)
```

## Compression

Large payloads are automatically compressed:

```python
agent = ProtectronAgent(
    ...,
    compression_enabled=True,      # Default: True
    compression_threshold=1024,    # Compress payloads > 1KB
)
```

This reduces bandwidth usage and improves reliability on slow connections.
