"""Agent Memory - A local-first, privacy-focused long-term memory system for AI agents."""

from .main import MemoryAgent
from .memory_store import MemoryStore
from .thread_manager import ThreadManager
from .fact_extractor import FactExtractor
from .fact_reconciler import FactReconciler
from .context_engine import ContextEngine
from .llm_client import LLMClient
from .config import Config, get_config, LLMConfig, ThreadConfig, DatabaseConfig, ContextEngineConfig

__version__ = "0.1.0"
__all__ = [
    "MemoryAgent",
    "MemoryStore",
    "ThreadManager",
    "FactExtractor",
    "FactReconciler",
    "ContextEngine",
    "LLMClient",
    "Config",
    "get_config",
    "LLMConfig",
    "ThreadConfig",
    "DatabaseConfig",
    "ContextEngineConfig",
]
