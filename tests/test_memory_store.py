"""Tests for agent-memory package."""

import pytest
from src.agent_memory.memory_store import MemoryStore
from src.agent_memory.thread_manager import ThreadManager
from src.agent_memory.fact_extractor import FactExtractor
from src.agent_memory.fact_reconciler import FactReconciler
from src.agent_memory.context_engine import ContextEngine


@pytest.fixture
def temp_db(tmp_path):
    """Create a temporary database for testing."""
    db_path = tmp_path / "test_memory.db"
    return str(db_path)


@pytest.fixture
def memory_store(temp_db):
    """Create a MemoryStore instance with a temporary database."""
    return MemoryStore(db_path=temp_db)


class TestMemoryStore:
    """Test cases for MemoryStore class."""

    def test_initialization(self, memory_store):
        """Test that MemoryStore initializes correctly."""
        assert memory_store.db_path is not None

    def test_save_thread(self, memory_store):
        """Test saving a thread to the database."""
        import time
        from datetime import datetime

        thread_data = {
            "thread_id": "test_thread_1",
            "user_id": "test_user",
            "content": {
                "synopsis": "Test thread summary",
                "topics": ["testing", "pytest"],
            },
            "meta": {"message_count": 2},
            "time_range": {"end": datetime.now().isoformat()},
        }
        memory_store.save_thread(thread_data)

    def test_save_and_get_facts(self, memory_store):
        """Test saving and retrieving facts."""
        from datetime import datetime
        import uuid

        facts = [
            {
                "id": str(uuid.uuid4()),
                "user_id": "test_user",
                "content": "User likes Python",
                "category": "preference",
                "confidence": 0.9,
                "source_thread_id": "test_thread_1",
                "created_at": datetime.now().isoformat(),
                "embedding": [0.1, 0.2, 0.3],
            }
        ]
        memory_store.save_facts(facts)
        retrieved_facts = memory_store.get_user_facts("test_user")
        assert len(retrieved_facts) == 1
        assert retrieved_facts[0]["content"] == "User likes Python"

    def test_update_fact(self, memory_store):
        """Test updating a fact's confidence."""
        from datetime import datetime
        import uuid

        fact_id = str(uuid.uuid4())
        facts = [
            {
                "id": fact_id,
                "user_id": "test_user",
                "content": "User likes testing",
                "category": "preference",
                "confidence": 0.8,
                "source_thread_id": "test_thread_1",
                "created_at": datetime.now().isoformat(),
            }
        ]
        memory_store.save_facts(facts)
        memory_store.update_fact(fact_id, 0.95)

    def test_delete_fact(self, memory_store):
        """Test soft deleting a fact."""
        from datetime import datetime
        import uuid

        fact_id = str(uuid.uuid4())
        facts = [
            {
                "id": fact_id,
                "user_id": "test_user",
                "content": "To be deleted",
                "category": "preference",
                "confidence": 0.9,
                "source_thread_id": "test_thread_1",
                "created_at": datetime.now().isoformat(),
            }
        ]
        memory_store.save_facts(facts)
        memory_store.delete_fact(fact_id)
        retrieved_facts = memory_store.get_user_facts("test_user")
        assert len(retrieved_facts) == 0

    def test_clear_user_data(self, memory_store):
        """Test clearing all user data."""
        from datetime import datetime
        import uuid

        facts = [
            {
                "id": str(uuid.uuid4()),
                "user_id": "test_user",
                "content": "Test fact",
                "category": "preference",
                "confidence": 0.9,
                "source_thread_id": "test_thread_1",
                "created_at": datetime.now().isoformat(),
            }
        ]
        memory_store.save_facts(facts)
        memory_store.clear_user_data("test_user")
        retrieved_facts = memory_store.get_user_facts("test_user")
        assert len(retrieved_facts) == 0


class TestThreadManager:
    """Test cases for ThreadManager class."""

    def test_thread_manager_initialization(self):
        """Test that ThreadManager initializes correctly."""
        tm = ThreadManager(user_id="test_user")
        assert tm.user_id == "test_user"
        assert tm.thread_id is not None
        assert len(tm.buffer) == 0

    def test_add_message(self):
        """Test adding messages to the buffer."""
        tm = ThreadManager(user_id="test_user")
        tm.add_message("user", "Hello")
        assert len(tm.buffer) == 1
        assert tm.buffer[0]["content"] == "Hello"


class TestFactExtractor:
    """Test cases for FactExtractor class."""

    def test_fact_extractor_initialization(self):
        """Test that FactExtractor initializes correctly."""
        fe = FactExtractor()
        assert fe is not None


class TestFactReconciler:
    """Test cases for FactReconciler class."""

    def test_fact_reconciler_initialization(self, memory_store):
        """Test that FactReconciler initializes correctly."""
        fr = FactReconciler(memory_store=memory_store)
        assert fr.store == memory_store


class TestContextEngine:
    """Test cases for ContextEngine class."""

    def test_context_engine_initialization(self, temp_db):
        """Test that ContextEngine initializes correctly."""
        ce = ContextEngine(db_path=temp_db)
        assert ce.db_path == temp_db
