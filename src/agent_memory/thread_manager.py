import time
import json
import uuid
from typing import List, Dict, Optional, Union
from datetime import datetime
from .llm_client import LLMClient
from .logger import logger
from .config import get_config


config = get_config()


# --- PROMPT TEMPLATE ---
SUMMARIZER_PROMPT = """
You are an expert technical scribe. Summarize the following conversation thread into a JSON object.

INPUT:
{chat_log}

RULES:
1. "synopsis": 1-2 sentence neutral overview of intent and outcome.
2. "topics": 2-5 high-level keywords.
3. "open_questions": Unresolved questions requiring follow-up.
4. "resolution_status": "resolved" or "ongoing".
5. DO NOT infer permanent user attributes (e.g., "User is a React dev").

OUTPUT FORMAT (JSON ONLY):
{
  "synopsis": "string",
  "topics": ["string"],
  "open_questions": ["string"],
  "resolution_status": "string"
}
"""

class ThreadManager:
    def __init__(self, user_id: str, llm_client: Optional[LLMClient] = None):
        self.user_id = user_id
        self.buffer: List[Dict] = []
        self.last_activity_ts: float = 0.0
        self.thread_id: str = str(uuid.uuid4())
        self.llm_client = llm_client or LLMClient()

        # In a real app, you would load existing state from DB here
        logger.info(f"[{user_id}] Session initialized.")

    def check_timeout_flush(self, current_ts: Optional[float] = None) -> Optional[Dict]:
        """
        Public method to check and flush if timeout occurred, 
        without adding a new message yet.
        """
        if current_ts is None:
            current_ts = time.time()
            
        if self.buffer and (current_ts - self.last_activity_ts > config.thread.timeout_seconds):
            logger.info(f"Timeout detected (Pre-check) ({current_ts - self.last_activity_ts:.0f}s > {config.thread.timeout_seconds}s). Flushing thread...")
            return self._flush_and_summarize()
        return None

    def add_message(self, role: str, content: str, timestamp: Optional[float] = None) -> Optional[Dict]:
        """
        Main entry point. Adds a message and checks if we need to 
        close the previous thread first.
        Returns the summary if a flush occurred, else None.
        """
        if timestamp is None:
            timestamp = time.time()

        summary = None
        # 1. CHECK BOUNDARIES
        # If buffer exists AND time gap is too large, flush the old thread.
        if self.buffer and (timestamp - self.last_activity_ts > config.thread.timeout_seconds):
            logger.info(f"Timeout detected ({timestamp - self.last_activity_ts:.0f}s > {config.thread.timeout_seconds}s). Flushing thread...")
            summary = self._flush_and_summarize()

        # 2. UPDATE STATE
        self.buffer.append({
            "role": role,
            "content": content,
            "timestamp": timestamp
        })
        self.last_activity_ts = timestamp
        
        # 3. SAFETY CHECK (Optional)
        # If buffer gets massive, force a flush to protect LLM context window
        # (Simplified logic: assuming ~4 chars per token)
        current_buffer_size = sum(len(m['content']) for m in self.buffer) / 4
        if current_buffer_size > config.thread.max_buffer_tokens:
            logger.warning("Max token limit reached. Forcing flush...")
            # If we already got a summary from timeout, this might overwrite or double flush.
            # Ideally handle this cleaner, but for now we prioritize the safety flush.
            s2 = self._flush_and_summarize()
            if s2: summary = s2
            
        return summary

    def _flush_and_summarize(self) -> Optional[Dict]:
        """
        Orchestrates the closing of a thread:
        1. Snapshots the buffer
        2. Calls LLM to summarize
        3. Persists to 'DB'
        4. Resets buffer for new thread
        
        Returns: The full episodic unit (summary) if successful.
        """
        if not self.buffer:
            return None

        # Snapshot data
        thread_payload = list(self.buffer)
        start_ts = thread_payload[0]['timestamp']
        end_ts = thread_payload[-1]['timestamp']
        
        # Call LLM
        logger.info(f"Summarizing thread {self.thread_id} ({len(thread_payload)} msgs)...")
        summary_data = self.llm_client.summarize_thread(thread_payload)
        
        # Construct the final storage object (Phase 1 Output)
        episodic_unit = {
            "thread_id": self.thread_id,
            "user_id": self.user_id,
            "time_range": {
                "start": datetime.fromtimestamp(start_ts).isoformat(),
                "end": datetime.fromtimestamp(end_ts).isoformat()
            },
            "content": summary_data,
            "meta": {
                "message_count": len(thread_payload)
            }
        }
        
        # Persist (Simulated)
        self._persist_to_db(episodic_unit)

        # Reset State
        self.buffer = []
        self.thread_id = str(uuid.uuid4()) # Generate new ID for next thread
        
        return episodic_unit

    def _mock_llm_call(self, chat_log: List[Dict]) -> Dict:
        # DEPRECATED: Use LLMClient
        return {}

    def _persist_to_db(self, data: Dict):
        """
        Replace with SQL INSERT.
        """
        logger.info(f"PERSISTED THREAD: {data['thread_id']}")
        # print(json.dumps(data, indent=2))
        logger.debug("-" * 40)

    def close_session(self):
        """Call this when user explicitly quits or app shuts down."""
        logger.info("Explicit session close")
        return self._flush_and_summarize()

# --- RUN THE SIMULATION ---
if __name__ == "__main__":
    tm = ThreadManager(user_id="user_123")

    # 1. Active conversation
    tm.add_message("user", "Hi, how do I install Pydantic?", time.time())
    tm.add_message("assistant", "pip install pydantic", time.time() + 2)
    
    # 2. User goes away for 2 hours (Simulating time jump)
    future_time = time.time() + 7200 
    
    # 3. User returns with a new topic
    tm.add_message("user", "Okay, now how do I cook pasta?", future_time)
    
    # 4. Finish
    tm.close_session()