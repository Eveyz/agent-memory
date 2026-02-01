import time
import json
from .thread_manager import ThreadManager
from .fact_extractor import FactExtractor
from .fact_reconciler import FactReconciler
from .memory_store import MemoryStore
from .context_engine import ContextEngine
from .logger import logger

from .llm_client import LLMClient


class MemoryAgent:
    def __init__(self, user_id: str):
        self.user_id = user_id
        
        # Initialize Components
        self.llm_client = LLMClient()
        self.store = MemoryStore()
        self.thread_manager = ThreadManager(user_id, self.llm_client)
        self.extractor = FactExtractor(self.llm_client)
        self.reconciler = FactReconciler(self.store, self.llm_client)
        self.context_engine = ContextEngine(llm_client=self.llm_client)

        logger.info(f"Agent initialized for {user_id}")

    def chat(self, user_message: str):
        """
        The Hot Path: What happens in real-time when user speaks.
        """
        logger.info(f"USER: {user_message}")

        # 0. CHECK FOR TIMEOUTS (Before Retrieval)
        # If the user has been away, we need to flush the OLD thread memory 
        # so it is available for retrieval right now.
        timeout_summary = self.thread_manager.check_timeout_flush()
        if timeout_summary:
            self._process_memory_pipeline(timeout_summary)
        
        # 1. RETRIEVE Context (Phase 5)
        # We search for memories relevant to the CURRENT message
        relevant_facts = self.context_engine.retrieve_context(
            self.user_id, query=user_message
        )
        
        # 2. CONSTRUCT System Prompt (Phase 6)
        system_prompt = self._build_system_prompt(relevant_facts)
        
        # 3. GENERATE Response (The LLM)
        # client.chat.completions.create(messages=[system, user_msg]...)
        response = self.llm_client.chat_completion([{"role": "user", "content": user_message}], relevant_facts)
        logger.info(f"AGENT: {response}")
        
        # 4. BUFFER the interaction (Phase 1)
        # We add both sides to the thread buffer
        # In a real async system, we would just add to buffer here.
        # But for this synchronous demo, we check if a summary was returned directly.
        summary = self.thread_manager.add_message("user", user_message)
        summary2 = self.thread_manager.add_message("assistant", response)
        
        # If either add_message triggered a flush, specific summary will be populated.
        recent_summary = summary or summary2
        
        # 5. ASYNC MEMORY PROCESSING (The background loop)
        # In prod, put this in a Celery task or background thread
        if recent_summary:
            self._process_memory_pipeline(recent_summary)

    def _build_system_prompt(self, facts: list) -> str:
        """
        Phase 6: The Injection Interface
        """
        base_prompt = "You are a helpful assistant."
        
        if not facts:
            return base_prompt
            
        # Strict formatting
        memory_block = "\n".join(facts)
        return f"""{base_prompt}

<user_memory>
The following facts are known about the user from previous conversations. 
Use them to personalize your response, but do not explicitly mention "I recall from your memory".
{memory_block}
</user_memory>
"""

    def _process_memory_pipeline(self, thread_summary: dict):
        """
        Checks if the thread is finished. If so, runs the extraction pipeline.
        """
        logger.info("Triggering Memory Pipeline...")
        raw_facts = self.extractor.extract_facts_from_thread(thread_summary)
        self.reconciler.reconcile(raw_facts, self.user_id)

    def _mock_llm_response(self, query, facts):
        # DEPRECATED: Use LLMClient
        pass

# --- RUN THE AGENT ---
# --- RUN THE AGENT ---
if __name__ == "__main__":
    import time
    
    # 1. Initialize
    agent = MemoryAgent("user_test_001")
    
    # 2. CLEAR DB for testing (OPTIONAL - Comment out to keep ingested data)
    import sqlite3
    # conn = sqlite3.connect("memory_agent.db")
    # conn.execute("DELETE FROM facts WHERE user_id='user_test_001'")
    # conn.execute("DELETE FROM threads WHERE user_id='user_test_001'")
    # conn.commit()
    # conn.close()
    
    print("\n--- TURN 1: Initial Query ---")
    agent.chat("Hi, I'm a Python developer and I use Pydantic.")
    
    # 3. Simulate Thread Timeout / Flush
    logger.info("SIMULATING THREAD TIMEOUT")
    # We cheat by manually setting the last activity time to be old
    agent.thread_manager.last_activity_ts = time.time() - 4000

    logger.info("TURN 2: New Conversation (Triggers Flush of Thread 1)")
    agent.chat("What did I tell you about my CUDA problems earlier?")
    
    # 4. Verify Facts in DB
    logger.info("VERIFYING DB")
    conn = sqlite3.connect("memory_agent.db")
    cursor = conn.cursor()

    # Debug: Check all users
    all_facts = cursor.execute("SELECT user_id, content FROM facts").fetchall()
    logger.debug(f"ALl Facts: {all_facts}")

    facts = cursor.execute("SELECT content, category FROM facts WHERE user_id='user_test_001'").fetchall()
    logger.info(f"Found {len(facts)} facts for user_test_001:")
    for f in facts:
        logger.info(f" - [{f[1]}] {f[0]}")
    conn.close()