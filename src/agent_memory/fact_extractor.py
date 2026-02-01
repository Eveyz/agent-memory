import json
import uuid
from typing import List, Dict, Optional
from datetime import datetime

# Assuming you put the Pydantic models in a file called models.py
# from models import AtomicFact, FactCategory

from .llm_client import LLMClient
from .logger import logger


class FactExtractor:
    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client or LLMClient()

    def extract_facts_from_thread(self, thread_summary: Dict) -> List[Dict]:
        """
        Takes a finalized thread summary object and distills it into facts.
        """
        logger.info(f"Extracting facts from Thread: {thread_summary['thread_id']}")
        
        # 1. Prepare the Prompt
        # We pass the Synopsis and Topics, as they contain the high-level context
        prompt_input = json.dumps({
            "synopsis": thread_summary['content']['synopsis'],
            "topics": thread_summary['content']['topics'],
            "user_sentiment": thread_summary['meta'].get("user_sentiment")
        })

        # 2. Call LLM
        raw_facts = self.llm_client.extract_facts(prompt_input)
        
        # 3. Enrich and Validate
        validated_facts = []
        for f in raw_facts:
            # Generate and cache embedding for efficient retrieval
            embedding = self.llm_client.get_embedding(f["content"])
            # Add lineage tracking (Where did this fact come from?)
            fact_record = {
                "id": str(uuid.uuid4()),
                "content": f["content"],
                "category": f["category"],
                "confidence": f["confidence"],
                "source_thread_id": thread_summary['thread_id'],
                "created_at": datetime.now().isoformat(),
                "status": "active", # active, archived, deleted
                "embedding": embedding
            }
            validated_facts.append(fact_record)
            
        return validated_facts

    def _mock_llm_extraction(self, input_json: str) -> List[Dict]:
        # DEPRECATED: Use LLMClient
        return []

# --- INTEGRATION TEST ---
if __name__ == "__main__":
    # 1. Load the Output from Phase 1 (The Thread Summary)
    # This simulates the object we created in thread_manager.py
    mock_thread_summary = {
        "thread_id": "550e8400-e29b-41d4-a716-446655440000",
        "time_range": {"start": "2023-10-27T10:00:00", "end": "2023-10-27T10:05:00"},
        "content": {
            "synopsis": "User asked for help creating a Python class for memory management using Pydantic.",
            "topics": ["Python", "Pydantic", "Coding"],
        },
        "meta": {"user_sentiment": "neutral"}
    }

    # 2. Run Extraction
    extractor = FactExtractor()
    new_facts = extractor.extract_facts_from_thread(mock_thread_summary)

    # 3. View Results
    logger.info(f"EXTRACTED {len(new_facts)} NEW FACTS:")
    print(json.dumps(new_facts, indent=2))