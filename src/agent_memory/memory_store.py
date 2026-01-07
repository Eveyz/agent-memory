import json
import sqlite3
import uuid
from datetime import datetime
from typing import Dict, List, Optional


class MemoryStore:
    def __init__(self, db_path="memory_agent.db"):
        self.db_path = db_path
        self._initialize_db()

    def _get_conn(self):
        return sqlite3.connect(self.db_path)

    def _initialize_db(self):
        """
        Sets up the schema.
        Note: We use explicit Foreign Keys to link Facts back to Threads.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        # 1. Threads Table (The Episodic Log)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS threads (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            synopsis TEXT,
            topics TEXT, -- Stored as JSON string
            meta TEXT,   -- Stored as JSON string
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # 2. Facts Table (The Semantic Profile)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS facts (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            content TEXT NOT NULL,
            category TEXT,
            confidence REAL,
            source_thread_id TEXT,
            status TEXT DEFAULT 'active', -- 'active', 'deleted', 'archived'
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(source_thread_id) REFERENCES threads(id)
        )
        """)

        conn.commit()
        conn.close()
        print(f"📦 Database initialized at {self.db_path}")

    # --- WRITE OPERATIONS ---

    def save_thread(self, thread_data: Dict):
        """
        Persists the output from Phase 1.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        try:
            cursor.execute(
                """
                INSERT INTO threads (id, user_id, synopsis, topics, meta, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    thread_data["thread_id"],
                    thread_data["user_id"],
                    thread_data["content"]["synopsis"],
                    json.dumps(thread_data["content"]["topics"]),
                    json.dumps(thread_data["meta"]),
                    thread_data["time_range"]["end"],  # Use end time as the reference
                ),
            )
            conn.commit()
            print(f"💾 Thread saved: {thread_data['thread_id']}")
        except Exception as e:
            print(f"❌ Error saving thread: {e}")
        finally:
            conn.close()

    def save_facts(self, facts: List[Dict]):
        """
        Persists the output from Phase 2.
        """
        if not facts:
            return

        conn = self._get_conn()
        cursor = conn.cursor()

        try:
            for fact in facts:
                # Ensure we have an ID
                f_id = fact.get("id", str(uuid.uuid4()))
                u_id = fact.get("user_id", "unknown_user")
                print(f"DEBUG: Saving fact for user_id='{u_id}'")

                cursor.execute(
                    """
                    INSERT INTO facts (id, user_id, content, category, confidence, source_thread_id, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        f_id,
                        u_id,
                        fact["content"],
                        fact["category"],
                        fact["confidence"],
                        fact["source_thread_id"],
                        "active",
                        fact["created_at"],
                    ),
                )
            conn.commit()
            print(f"💾 Saved {len(facts)} new facts.")
        except Exception as e:
            print(f"❌ Error saving facts: {e}")
        finally:
            conn.close()

    # --- READ/UPDATE OPERATIONS ---

    def get_user_facts(self, user_id: str) -> List[Dict]:
        """
        Retrieves the "Active Memory" for a user.
        This is what we will eventually feed into the Context Engine.
        """
        conn = self._get_conn()
        conn.row_factory = sqlite3.Row  # To access columns by name
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT id, content, category, confidence, created_at
            FROM facts
            WHERE user_id = ? AND status = 'active'
            ORDER BY confidence DESC, created_at DESC
        """,
            (user_id,),
        )

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def update_fact(self, fact_id: str, new_confidence: float):
        """
        Updates an existing fact's confidence and refreshes timestamp.
        """
        conn = self._get_conn()
        try:
            conn.execute(
                "UPDATE facts SET confidence = ?, created_at = CURRENT_TIMESTAMP WHERE id = ?",
                (new_confidence, fact_id)
            )
            conn.commit()
            print(f"🔄 Updated fact {fact_id} (conf={new_confidence})")
        except Exception as e:
            print(f"❌ Error updating fact: {e}")
        finally:
            conn.close()

    def delete_fact(self, fact_id: str):
        """
        Soft delete. Never actually remove data, just hide it.
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute("UPDATE facts SET status = 'deleted' WHERE id = ?", (fact_id,))
        conn.commit()
        conn.close()
        print(f"🗑️  Fact {fact_id} soft-deleted.")

    def clear_user_data(self, user_id: str):
        """
        Hard delete of all data for a user. Useful for testing/resetting.
        """
        conn = self._get_conn()
        try:
            conn.execute("DELETE FROM facts WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM threads WHERE user_id = ?", (user_id,))
            conn.commit()
            print(f"🧹 Cleared all data for {user_id}")
        except Exception as e:
            print(f"❌ Error clearing data: {e}")
        finally:
            conn.close()


# --- INTEGRATION TEST ---
if __name__ == "__main__":
    db = MemoryStore()

    # 1. Simulate data coming from Phase 1 (Thread Manager)
    mock_thread = {
        "thread_id": "thread_abc123",
        "user_id": "user_123",
        "time_range": {"end": datetime.now().isoformat()},
        "content": {
            "synopsis": "User discussed React state management.",
            "topics": ["React", "Redux"],
        },
        "meta": {"msg_count": 5},
    }
    db.save_thread(mock_thread)

    # 2. Simulate data coming from Phase 2 (Fact Extractor)
    mock_facts = [
        {
            "id": str(uuid.uuid4()),
            "content": "User prefers Redux over Context API",
            "category": "preference",
            "confidence": 0.9,
            "source_thread_id": "thread_abc123",
            "created_at": datetime.now().isoformat(),
        },
        {
            "id": str(uuid.uuid4()),
            "content": "User is a React Developer",
            "category": "skill",
            "confidence": 0.85,
            "source_thread_id": "thread_abc123",
            "created_at": datetime.now().isoformat(),
        },
    ]
    db.save_facts(mock_facts)

    # 3. Verify Retrieval
    print("\n--- Current User Memory ---")
    current_memory = db.get_user_facts("user_123")
    for m in current_memory:
        print(f"[{m['category'].upper()}] {m['content']} ({m['confidence'] * 100}%)")
