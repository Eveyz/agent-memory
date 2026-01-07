import json
import time
from typing import List, Dict
from .llm_client import LLMClient
from .thread_manager import ThreadManager
from .fact_extractor import FactExtractor
from .fact_reconciler import FactReconciler
from .memory_store import MemoryStore

class IngestionEngine:
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.llm_client = LLMClient()
        self.store = MemoryStore()
        
        # We need these to manually trigger the pipeline
        self.thread_manager = ThreadManager(user_id, self.llm_client)
        self.extractor = FactExtractor(self.llm_client)
        self.reconciler = FactReconciler(self.store, self.llm_client)

    def ingest_file(self, file_path: str, clear_db: bool = False):
        if clear_db:
             self.store.clear_user_data(self.user_id)
             
        print(f"📂 Loading chat history from {file_path}...")
        try:
            with open(file_path, "r") as f:
                threads = json.load(f)
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            return

        print(f"found {len(threads)} threads. Processing...")
        
        for i, thread_data in enumerate(threads):
            print(f"\n--- Processing Thread {i+1}/{len(threads)} ---")
            messages = thread_data.get("messages", [])
            
            # 1. Feed messages into ThreadManager
            # To simulate a 'completed' thread, we simply pass them all in.
            # Then we force a summarize call using the messages directly.
            
            # Note: ThreadManager logic relies on timeouts to flush. 
            # For ingestion, we want to bypass the buffer and just process the list.
            
            # A. Summarize
            print(f"   Summarizing {len(messages)} messages...")
            summary_data = self.llm_client.summarize_thread(messages)
            
            # Construct Episodic Unit
            t_id = thread_data.get("thread_id", f"ingest_{time.time()}")
            episodic_unit = {
                "thread_id": t_id,
                "user_id": self.user_id,
                "time_range": {
                    "start": str(messages[0]['timestamp']),
                    "end": str(messages[-1]['timestamp'])
                },
                "content": summary_data,
                "meta": {"msg_count": len(messages), "source": "ingestion"}
            }
            
            # Persist Thread
            # We access the store directly since ThreadManager usually does this internally
            self.store.save_thread(episodic_unit)
            
            # B. Extract Facts
            print("   Extracting facts...")
            raw_facts = self.extractor.extract_facts_from_thread(episodic_unit)
            
            # C. Reconcile
            print("   Reconciling memory...")
            self.reconciler.reconcile(raw_facts, self.user_id)
            
        print("\n✅ Ingestion Complete!")

if __name__ == "__main__":
    import sys
    
    # Default file path
    file_path = "data/mock_chat_history.json"
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
        
    engine = IngestionEngine("user_test_001")
    engine.ingest_file(file_path, clear_db=True)
