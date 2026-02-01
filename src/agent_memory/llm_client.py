import json
import requests
from typing import List, Dict, Any, Optional
from .logger import logger
from .config import get_config


config = get_config()


class LLMClient:
    """
    Real Client for LLM interactions via REST API.
    Defaults to local Ollama instance.
    """
    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        embedding_model: Optional[str] = None
    ):
        self.base_url = (base_url or config.llm.base_url).rstrip("/")
        self.api_key = api_key or config.llm.api_key
        self.model = model or config.llm.model
        self.embedding_model = embedding_model or config.llm.embedding_model
        logger.info(f"Connected to LLM at {self.base_url} (Chat: {self.model}, Embed: {self.embedding_model})")

    def _make_request(self, endpoint: str, payload: Dict) -> Dict:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        try:
            response = requests.post(f"{self.base_url}/{endpoint}", json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"API Call Failed: {e}")
            return {}

    def chat_completion(self, messages: List[Dict], facts: Optional[List[str]] = None, json_mode: bool = False) -> str:
        """
        Generic chat completion wrapper.
        """
        # Inject facts into system prompt if provided
        final_messages = list(messages)
        if facts:
            system_msg = "You are a helpful assistant. use these facts to answer: " + "\n".join(facts)
            # If there is already a system message, append to it, otherwise insert new one
            if final_messages[0]['role'] == 'system':
                final_messages[0]['content'] += f"\n\nCONTEXT:\n{system_msg}"
            else:
                final_messages.insert(0, {"role": "system", "content": system_msg})

        payload = {
            "model": self.model,
            "messages": final_messages,
            "temperature": config.llm.temperature
        }
        
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        data = self._make_request("chat/completions", payload)
        
        try:
            return str(data["choices"][0]["message"]["content"])
        except (KeyError, IndexError):
            return ""

    def get_embedding(self, text: str) -> List[float]:
        """
        Get vector embedding for text.
        """
        # OpenAI/Ollama compatible embeddings endpoint
        payload = {
            "model": self.embedding_model,
            "input": text
        }
        # Note: Ollama sometimes uses /api/embeddings or /v1/embeddings depending on version.
        # We assume standard OpenAI compatible /v1/embeddings here.
        data = self._make_request("embeddings", payload)
        
        try:
            embedding = data["data"][0]["embedding"]
            if isinstance(embedding, list):
                return embedding
            return []
        except (KeyError, IndexError):
            # Fallback for some Ollama setups that return plain dict
            embedding = data.get("embedding", [])
            if isinstance(embedding, list):
                return embedding
            return []

    def summarize_thread(self, chat_log: List[Dict]) -> Dict:
        prompt = f"""
        Summarize the following conversation thread into a JSON object.
        
        INPUT:
        {json.dumps(chat_log, default=str)}
        
        REQUIREMENTS:
        - "synopsis": 1-2 sentence overview.
        - "topics": List of keywords.
        - "open_questions": List of strings.
        - "resolution_status": "resolved" or "ongoing".
        
        Return ONLY valid JSON.
        """
        
        response = self.chat_completion(
            messages=[{"role": "user", "content": prompt}], 
            json_mode=True
        )
        
        try:
            result = json.loads(response)
            if isinstance(result, dict):
                return result
            return {"synopsis": "Error parsing summary", "topics": [], "meta": {}}
        except json.JSONDecodeError:
            logger.warning("Parsed invalid JSON from summary, returning empty.")
            return {"synopsis": "Error parsing summary", "topics": [], "meta": {}}

    def extract_facts(self, prompt_input: str) -> List[Dict]:
        prompt = f"""
        Extract user facts from this thread summary. 
        Return a JSON object with a key "facts" containing a list of objects.
        
        INPUT:
        {prompt_input}
        
        RULES:
        1. "content": The fact string.
        2. "category": "skill", "goal", "preference", "identity", or "constraint".
        3. "confidence": float 0.0-1.0.
        4. "Anti-Facts": If the user says "I don't use X anymore" or "I stopped Y", extract: "[STOPPED] User stopped using X". Mark as 'constraint' or 'preference' with confidence 1.0.
        
        Return ONLY valid JSON.
        """
        
        response = self.chat_completion(
            messages=[{"role": "user", "content": prompt}], 
            json_mode=True
        )
        
        try:
            data = json.loads(response)
            if isinstance(data, dict):
                facts = data.get("facts", [])
                if isinstance(facts, list):
                    return facts
            return []
        except json.JSONDecodeError:
            logger.warning("Parsed invalid JSON from extraction.")
            return []

    def reconcile_facts(self, existing: List[Dict], new_facts: List[Dict]) -> List[Dict]:
        prompt = f"""
        Reconcile new facts with existing memory.
        
        EXISTING:
        {json.dumps(existing)}
        
        NEW:
        {json.dumps(new_facts)}
        
        Return a JSON object with a key "plan" containing a list of operations.
        Each operation: {{"action": "ADD"|"UPDATE"|"REPLACE"|"IGNORE", "target_id": "...", "new_fact": "...", "new_confidence": ...}}
        
        Return ONLY valid JSON.
        """
        
        response = self.chat_completion(
            messages=[{"role": "user", "content": prompt}], 
            json_mode=True
        )
        
        try:
            data = json.loads(response)
            if isinstance(data, dict):
                plan = data.get("plan", [])
                if isinstance(plan, list):
                    return plan
            return []
        except json.JSONDecodeError:
            logger.warning("Parsed invalid JSON from reconciliation.")
            return []
