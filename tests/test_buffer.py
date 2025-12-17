"""Tests for event buffer."""

import tempfile
import threading
from pathlib import Path

import pytest

from protectron.buffer import EventBuffer
from protectron.events import Event, EventType
from protectron.exceptions import BufferFullError


@pytest.fixture
def sample_event(valid_agent_id):
    """Create a sample event for testing."""
    return Event(
        event_type=EventType.ACTION_COMPLETED,
        agent_id=valid_agent_id,
        event_name="test_action",
    )


class TestEventBuffer:
    """Tests for EventBuffer class."""

    def test_add_event(self, sample_event):
        """Test adding an event to the buffer."""
        buffer = EventBuffer(max_size=100)
        assert buffer.add(sample_event) is True
        assert buffer.size() == 1

    def test_add_many_events(self, sample_event, valid_agent_id):
        """Test adding multiple events."""
        buffer = EventBuffer(max_size=100)
        events = [
            Event(
                event_type=EventType.ACTION_COMPLETED,
                agent_id=valid_agent_id,
                event_name=f"action_{i}",
            )
            for i in range(10)
        ]
        count = buffer.add_many(events)
        assert count == 10
        assert buffer.size() == 10

    def test_get_batch(self, valid_agent_id):
        """Test getting a batch of events."""
        buffer = EventBuffer(max_size=100)
        for i in range(10):
            buffer.add(
                Event(
                    event_type=EventType.ACTION_COMPLETED,
                    agent_id=valid_agent_id,
                    event_name=f"action_{i}",
                )
            )

        batch = buffer.get_batch(5)
        assert len(batch) == 5
        assert buffer.size() == 5

    def test_get_batch_more_than_available(self, sample_event):
        """Test getting more events than available."""
        buffer = EventBuffer(max_size=100)
        buffer.add(sample_event)

        batch = buffer.get_batch(10)
        assert len(batch) == 1
        assert buffer.is_empty()

    def test_return_batch(self, valid_agent_id):
        """Test returning events to the buffer."""
        buffer = EventBuffer(max_size=100)
        events = [
            Event(
                event_type=EventType.ACTION_COMPLETED,
                agent_id=valid_agent_id,
                event_name=f"action_{i}",
            )
            for i in range(5)
        ]
        buffer.add_many(events)

        batch = buffer.get_batch(3)
        assert buffer.size() == 2

        buffer.return_batch(batch)
        assert buffer.size() == 5

    def test_peek(self, valid_agent_id):
        """Test peeking at events without removing them."""
        buffer = EventBuffer(max_size=100)
        for i in range(5):
            buffer.add(
                Event(
                    event_type=EventType.ACTION_COMPLETED,
                    agent_id=valid_agent_id,
                    event_name=f"action_{i}",
                )
            )

        peeked = buffer.peek(3)
        assert len(peeked) == 3
        assert buffer.size() == 5  # Events still in buffer

    def test_overflow_drop_oldest(self, valid_agent_id):
        """Test overflow with drop_oldest strategy."""
        buffer = EventBuffer(max_size=5, overflow_strategy="drop_oldest")

        for i in range(10):
            buffer.add(
                Event(
                    event_type=EventType.ACTION_COMPLETED,
                    agent_id=valid_agent_id,
                    event_name=f"action_{i}",
                )
            )

        assert buffer.size() == 5
        stats = buffer.stats()
        assert stats["total_dropped"] == 5

    def test_overflow_drop_newest(self, valid_agent_id):
        """Test overflow with drop_newest strategy."""
        buffer = EventBuffer(max_size=5, overflow_strategy="drop_newest")

        for i in range(10):
            result = buffer.add(
                Event(
                    event_type=EventType.ACTION_COMPLETED,
                    agent_id=valid_agent_id,
                    event_name=f"action_{i}",
                )
            )
            if i >= 5:
                assert result is False

        assert buffer.size() == 5

    def test_overflow_raise(self, valid_agent_id):
        """Test overflow with raise strategy."""
        buffer = EventBuffer(max_size=5, overflow_strategy="raise")

        for i in range(5):
            buffer.add(
                Event(
                    event_type=EventType.ACTION_COMPLETED,
                    agent_id=valid_agent_id,
                    event_name=f"action_{i}",
                )
            )

        with pytest.raises(BufferFullError):
            buffer.add(
                Event(
                    event_type=EventType.ACTION_COMPLETED,
                    agent_id=valid_agent_id,
                    event_name="overflow",
                )
            )

    def test_is_empty(self, sample_event):
        """Test is_empty method."""
        buffer = EventBuffer(max_size=100)
        assert buffer.is_empty() is True

        buffer.add(sample_event)
        assert buffer.is_empty() is False

    def test_is_full(self, valid_agent_id):
        """Test is_full method."""
        buffer = EventBuffer(max_size=5)
        assert buffer.is_full() is False

        for i in range(5):
            buffer.add(
                Event(
                    event_type=EventType.ACTION_COMPLETED,
                    agent_id=valid_agent_id,
                    event_name=f"action_{i}",
                )
            )

        assert buffer.is_full() is True

    def test_clear(self, valid_agent_id):
        """Test clearing the buffer."""
        buffer = EventBuffer(max_size=100)
        for i in range(10):
            buffer.add(
                Event(
                    event_type=EventType.ACTION_COMPLETED,
                    agent_id=valid_agent_id,
                    event_name=f"action_{i}",
                )
            )

        cleared = buffer.clear()
        assert cleared == 10
        assert buffer.is_empty()

    def test_stats(self, valid_agent_id):
        """Test buffer statistics."""
        buffer = EventBuffer(max_size=10, overflow_strategy="drop_oldest")

        for i in range(15):
            buffer.add(
                Event(
                    event_type=EventType.ACTION_COMPLETED,
                    agent_id=valid_agent_id,
                    event_name=f"action_{i}",
                )
            )

        stats = buffer.stats()
        assert stats["current_size"] == 10
        assert stats["max_size"] == 10
        assert stats["total_added"] == 15
        assert stats["total_dropped"] == 5
        assert stats["utilization"] == 1.0

    def test_len(self, sample_event):
        """Test __len__ method."""
        buffer = EventBuffer(max_size=100)
        assert len(buffer) == 0

        buffer.add(sample_event)
        assert len(buffer) == 1

    def test_bool(self, sample_event):
        """Test __bool__ method."""
        buffer = EventBuffer(max_size=100)
        assert bool(buffer) is False

        buffer.add(sample_event)
        assert bool(buffer) is True

    def test_thread_safety(self, valid_agent_id):
        """Test thread safety of buffer operations."""
        buffer = EventBuffer(max_size=1000)
        errors = []

        def add_events():
            try:
                for i in range(100):
                    buffer.add(
                        Event(
                            event_type=EventType.ACTION_COMPLETED,
                            agent_id=valid_agent_id,
                            event_name=f"action_{i}",
                        )
                    )
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=add_events) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        assert buffer.size() == 1000

    def test_persist_to_disk(self, valid_agent_id):
        """Test persisting buffer to disk."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persist_path = Path(tmpdir) / "buffer.json"
            buffer = EventBuffer(max_size=100, persist_path=str(persist_path))

            for i in range(5):
                buffer.add(
                    Event(
                        event_type=EventType.ACTION_COMPLETED,
                        agent_id=valid_agent_id,
                        event_name=f"action_{i}",
                    )
                )

            count = buffer.persist_to_disk()
            assert count == 5
            assert persist_path.exists()

    def test_load_from_disk(self, valid_agent_id):
        """Test loading buffer from disk."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persist_path = Path(tmpdir) / "buffer.json"

            buffer1 = EventBuffer(max_size=100, persist_path=str(persist_path))
            for i in range(5):
                buffer1.add(
                    Event(
                        event_type=EventType.ACTION_COMPLETED,
                        agent_id=valid_agent_id,
                        event_name=f"action_{i}",
                    )
                )
            buffer1.persist_to_disk()

            buffer2 = EventBuffer(max_size=100, persist_path=str(persist_path))
            assert buffer2.size() == 5

    def test_invalid_overflow_strategy(self):
        """Test invalid overflow strategy raises error."""
        with pytest.raises(ValueError, match="overflow_strategy must be"):
            EventBuffer(max_size=100, overflow_strategy="invalid")
