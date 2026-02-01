"""Configuration management for agent-memory."""

import os
from typing import Optional
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class LLMConfig:
    """Configuration for LLM client."""

    base_url: str = field(default_factory=lambda: os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"))
    api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", "ollama"))
    model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "qwen3:8b"))
    embedding_model: str = field(default_factory=lambda: os.getenv("LLM_EMBEDDING_MODEL", "nomic-embed-text:v1.5"))
    temperature: float = field(default=0.7)
    timeout: int = 60


@dataclass
class ThreadConfig:
    """Configuration for thread management."""

    timeout_seconds: int = field(default_factory=lambda: int(os.getenv("THREAD_TIMEOUT", "3600")))
    max_buffer_tokens: int = field(default_factory=lambda: int(os.getenv("MAX_BUFFER_TOKENS", "2000")))


@dataclass
class DatabaseConfig:
    """Configuration for database."""

    path: str = field(default_factory=lambda: os.getenv("DB_PATH", "memory_agent.db"))


@dataclass
class ContextEngineConfig:
    """Configuration for context engine."""

    top_k: int = field(default_factory=lambda: int(os.getenv("CONTEXT_TOP_K", "5")))
    similarity_weight: float = 0.7
    recency_weight: float = 0.2
    confidence_weight: float = 0.1

    # Decay rates for different categories
    decay_rates: dict = field(default_factory=lambda: {
        "identity": 0.001,
        "skill": 0.002,
        "preference": 0.005,
        "goal": 0.05,
        "constraint": 0.002,
        "other": 0.01,
    })


@dataclass
class LoggingConfig:
    """Configuration for logging."""

    level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format: str = "%Y-%m-%d %H:%M:%S"


@dataclass
class Config:
    """Main configuration class."""

    llm: LLMConfig = field(default_factory=LLMConfig)
    thread: ThreadConfig = field(default_factory=ThreadConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    context_engine: ContextEngineConfig = field(default_factory=ContextEngineConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    @classmethod
    def from_env(cls) -> "Config":
        """Create configuration from environment variables."""
        return cls(
            llm=LLMConfig(),
            thread=ThreadConfig(),
            database=DatabaseConfig(),
            context_engine=ContextEngineConfig(),
            logging=LoggingConfig(),
        )

    @classmethod
    def from_file(cls, config_path: Optional[str] = None) -> "Config":
        """Create configuration from a file (e.g., config.json or config.yaml).

        For future implementation.
        """
        if config_path and os.path.exists(config_path):
            # TODO: Implement file-based configuration loading
            pass
        return cls.from_env()


# Global configuration instance
config: Config = Config.from_env()


def get_config() -> Config:
    """Get the global configuration instance."""
    return config


def reload_config() -> Config:
    """Reload configuration from environment variables."""
    global config
    config = Config.from_env()
    return config
