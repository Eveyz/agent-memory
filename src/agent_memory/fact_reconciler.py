import json
from typing import List, Dict, Optional

# --- PROMPT TEMPLATE ---
RECONCILIATION_PROMPT = """
You are a Memory Manager. Your goal is to merge NEW facts into an EXISTING knowledge base.

EXISTING MEMORY:
{existing_memory}

NEW FACTS:
{new_facts}

INSTRUCTIONS:
For each NEW fact, determine if it adds to, updates, or conflicts with Existing Memory.
1. If it's completely new -> "ADD"
2. If it matches an existing fact exactly -> "UPDATE" (Refreshes the timestamp/confidence)
3. If it CONTRADICTS an existing fact (e.g. "Lives in NY" vs "Lives in SF") -> "REPLACE" (New replaces Old)
4. If the existing fact is already more specific/accurate -> "IGNORE"

OUTPUT FORMAT (JSON List):
[
  {{"action": "ADD", "new_fact": "..."}},
  {{"action": "UPDATE", "target_id": "uuid-of-existing", "new_confidence": 0.9}},
  {{"action": "REPLACE", "target_id": "uuid-of-existing", "new_fact": "..."}},
  {{"action": "IGNORE", "reason": "..."}}
]
"""

from .llm_client import LLMClient
from .logger import logger


class FactReconciler:
    def __init__(self, memory_store, llm_client: Optional[LLMClient] = None):
        self.store = memory_store
        self.llm_client = llm_client or LLMClient()

    def reconcile(self, new_facts: List[Dict], user_id: str):
        """
        The Master Logic.
        1. Fetch 'Active' facts for user.
        2. Compare New vs Old using LLM.
        3. Execute the changes in the DB.
        """
        # 0. Enforce user_id on all new facts
        for f in new_facts:
            f['user_id'] = user_id

        # 1. Fetch Context
        # Optimization: In a huge system, filter by category first (e.g. only fetch 'identity' facts)
        existing_facts = self.store.get_user_facts(user_id)
        
        if not existing_facts:
            # Cold start: Just save everything
            logger.info("No existing memory. Adding all new facts.")
            self.store.save_facts(new_facts)
            return

        # 2. Prepare the Payload
        # We only need ID and Content for the prompt to save tokens
        existing_minified = [{"id": f["id"], "content": f["content"], "category": f["category"]} for f in existing_facts]
        new_minified = [{"content": f["content"], "category": f["category"], "confidence": f["confidence"]} for f in new_facts]

        logger.info(f"Reconciling {len(new_facts)} new facts against {len(existing_facts)} existing...")

        # 3. Call LLM
        plan = self.llm_client.reconcile_facts(existing_minified, new_minified)
        
        # 4. Execute Plan
        self._apply_changes(plan, new_facts, user_id)

    def _apply_changes(self, plan: List[Dict], new_facts_map: List[Dict], user_id: str):
        """
        Translates the LLM plan into DB operations.
        """
        facts_to_add = []
        
        for op in plan:
            if op['action'] == 'ADD':
                # Find the full fact object from the input list
                # (Simple linear search for demo, use dict map in prod)
                fact_obj = next((f for f in new_facts_map if f['content'] == op['new_fact']), None)
                if fact_obj:
                    facts_to_add.append(fact_obj)
            
            elif op['action'] == 'UPDATE':
                # Update confidence or timestamp in DB
                self.store.update_fact(op['target_id'], op['new_confidence'])

            elif op['action'] == 'REPLACE':
                # 1. Soft delete old
                self.store.delete_fact(op['target_id'])
                # 2. Add new (Find the object)
                fact_obj = next((f for f in new_facts_map if f['content'] == op['new_fact']), None)
                if fact_obj:
                    facts_to_add.append(fact_obj)
                logger.info(f"Replaced fact {op['target_id']}")

            elif op['action'] == 'IGNORE':
                logger.debug(f"Ignored redundant fact: {op.get('reason')}")

        # Batch insert new/replaced facts
        if facts_to_add:
            self.store.save_facts(facts_to_add)

    def _mock_llm_reconciliation(self, existing, new_facts) -> List[Dict]:
        # DEPRECATED: Use LLMClient
        return []

# --- INTEGRATION TEST ---
if __name__ == "__main__":
    from .memory_store import MemoryStore
    import uuid
    from datetime import datetime

    db = MemoryStore()
    reconciler = FactReconciler(db)
    
    # 1. Setup Initial State (User likes Redux)
    # Clear DB for clean test (optional)
    # db._get_conn().execute("DELETE FROM facts") 
    
    initial_fact = [{
        "id": str(uuid.uuid4()),
        "content": "User prefers Redux",
        "category": "preference",
        "confidence": 0.8,
        "source_thread_id": "init",
        "created_at": datetime.now().isoformat()
    }]
    db.save_facts(initial_fact)
    
    # 2. Simulate New "Incoming" Facts
    # - One is a duplicate (Redux)
    # - One is new (Ohio)
    incoming_facts = [
        {
            "id": str(uuid.uuid4()),
            "content": "User prefers Redux", # Duplicate
            "category": "preference",
            "confidence": 0.95,
            "source_thread_id": "thread_new",
            "created_at": datetime.now().isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "content": "User lives in Ohio", # New
            "category": "identity",
            "confidence": 1.0,
            "source_thread_id": "thread_new",
            "created_at": datetime.now().isoformat()
        }
    ]

    # 3. Run Reconciliation
    logger.info("Running Reconciliation")
    reconciler.reconcile(incoming_facts, "user_123")

    # 4. Verify Final State
    logger.info("Final DB State")
    final_facts = db.get_user_facts("user_123")
    for f in final_facts:
        print(f"- {f['content']} (Conf: {f['confidence']})")