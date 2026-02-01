import sqlite3
import json
import numpy as np
from typing import List, Dict, Optional
from datetime import datetime
from sklearn.metrics.pairwise import cosine_similarity
from contextlib import contextmanager
from .llm_client import LLMClient
from .logger import logger
from .config import get_config


config = get_config()


@contextmanager
def get_db_connection(db_path: str):
    """Context manager for database connections with proper error handling."""
    conn = sqlite3.connect(db_path)
    try:
        yield conn
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

class ContextEngine:
    def __init__(
        self,
        db_path: Optional[str] = None,
        llm_client: Optional[LLMClient] = None
    ):
        self.db_path = db_path or config.database.path
        self.llm_client = llm_client or LLMClient()
        self.decay_rates = config.context_engine.decay_rates
        self.similarity_weight = config.context_engine.similarity_weight
        self.recency_weight = config.context_engine.recency_weight
        self.confidence_weight = config.context_engine.confidence_weight

    def retrieve_context(self, user_id: str, query: str, top_k: Optional[int] = None) -> List[str]:
        """
        The main entry point.
        1. Fetch all active facts for user.
        2. Embed the query.
        3. Rank facts by Relevance + Freshness + Confidence.
        4. Return the top K strings.
        """
        if top_k is None:
            top_k = config.context_engine.top_k

        # 1. Fetch Candidates
        facts = self._fetch_active_facts(user_id)
        if not facts:
            return []

        # 2. Compute Embeddings (if not already cached in DB)
        # Note: In Phase 10, we move embedding generation to the "Save" step.
        query_vector = np.array(self.llm_client.get_embedding(query)).reshape(1, -1)

        # 3. Calculate Scores

        scored_facts = []
        for fact in facts:
            # A. Similarity Score
            # Use cached embedding if available, otherwise compute it
            embedding_data = fact.get('embedding')
            if embedding_data:
                # Parse JSON-encoded embedding
                try:
                    fact_vector = np.array(json.loads(embedding_data)).reshape(1, -1)
                except (json.JSONDecodeError, ValueError):
                    fact_vector = np.array(self.llm_client.get_embedding(fact['content'])).reshape(1, -1)
            else:
                fact_vector = np.array(self.llm_client.get_embedding(fact['content'])).reshape(1, -1)
            similarity = cosine_similarity(query_vector, fact_vector)[0][0]
            
            # B. Recency Score (Category-Based Half-Life)
            if fact['created_at']:
                 try:
                    days_old = (datetime.now() - datetime.fromisoformat(fact['created_at'])).days
                 except ValueError:
                    days_old = 0
            else:
                  days_old = 0

            rate = self.decay_rates.get(fact['category'], 0.01)
            recency = 1.0 / (1.0 + (rate * days_old))

            # C. Weighted Final Score
            final_score = (
                (similarity * self.similarity_weight) +
                (recency * self.recency_weight) +
                (fact['confidence'] * self.confidence_weight)
            )
            
            scored_facts.append({
                "content": fact['content'],
                "score": final_score,
                "category": fact['category']
            })

        # 4. Sort and Slice (Cluster Retrieval)
        # Sort by score descending
        scored_facts.sort(key=lambda x: x['score'], reverse=True)
        
        # Diversity Sampling: Ensure we don't just return 5 identities.
        # Simple algorithm: Take top K-1 strictly by score.
        # For the Kth slot, try to find a high-scoring item from a missing category.
        
        top_results = []
        if not scored_facts:
            return []
            
        # If requested K is large enough, just standard sort might be okay, 
        # but let's try to mix it up if K >= 3
        if top_k < 3 or len(scored_facts) <= top_k:
            top_results = scored_facts[:top_k]
        else:
            # Take top K-1
            top_results = scored_facts[:top_k-1]
            existing_categories = {f['category'] for f in top_results}
            
            # Look for a candidate for the final slot
            candidate = None
            for f in scored_facts[top_k-1:]:
                if f['category'] not in existing_categories:
                    # Found a different category!
                    candidate = f
                    break
            
            if candidate:
                top_results.append(candidate)
            else:
                # Fallback to the next best
                top_results.append(scored_facts[top_k-1])

        # 5. Format for Injection
        # Returns a clean list of strings
        return [f"- {f['content']} ({f['category']})" for f in top_results]

    def _fetch_active_facts(self, user_id: str) -> List[Dict]:
        with get_db_connection(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT content, category, confidence, created_at, embedding
                FROM facts
                WHERE user_id = ? AND status = 'active'
            """, (user_id,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

# --- INTEGRATION TEST ---
if __name__ == "__main__":
    engine = ContextEngine()
    
    # 1. Assume we have facts in DB from previous phases:
    # - "User is a React Developer"
    # - "User prefers Redux"
    # - "User lives in Ohio"
    
    # 2. User asks a coding question
    query = "How do I manage state in my web app?"
    logger.info(f"Query: '{query}'")

    context = engine.retrieve_context(user_id="user_123", query=query, top_k=3)

    logger.info("INJECTED CONTEXT:")
    for item in context:
        print(item)