# Agent Memory 🧠

A local-first, privacy-focused long-term memory system for AI agents.

## Overview

Typically, LLMs have a "context window" limitation. They forget what you said 100 messages ago. **Agent Memory** solves this by:
1.  **Breaking conversations into threads** (episodes).
2.  **Summarizing closed threads** into compact notes.
3.  **Extracting atomic facts** from those summaries (e.g., "User is a Python developer").
4.  **Reconciling facts** over time (handling changes like "User stopped using VS Code").
5.  **Injecting relevant context** into new conversations.

Built to run 100% locally with [Ollama](https://ollama.com).

## Key Features

- **Episodic & Semantic Memory**: Stores both what happened (threads) and what is known (facts).
- **Auto-Reconciliation**: Intelligently handles conflicting facts (e.g., moving cities, changing tools).
- **Anti-Fact Detection**: Explicitly learns when you *stop* doing something.
- **Smart Decay**: Memories fade at different rates (Goals fade fast, Identity traits stay forever).
- **Local-First**: Works with any OpenAI-compatible API (default: Ollama).

## Installation

1.  **Clone the repo**:
    ```bash
    git clone https://github.com/your-username/agent-memory.git
    cd agent-memory
    ```

2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
    *or install as a package:*
    ```bash
    pip install -e .
    ```

3.  **Setup Ollama**:
    Ensure [Ollama](https://ollama.com) is installed and running. Pull the required models:
    ```bash
    ollama pull llama3       # For Chat (or qwen:7b, mistral, etc.)
    ollama pull all-minilm   # For Embeddings
    # (Note: Configuration is in src/llm_client.py)
    ```

## Usage

### 1. Ingest Chat History
If you have existing chat logs (e.g., from ChatGPT exports), you can ingest them to "bootstrap" the memory.

1.  Format your data as JSON (see `data/export_instructions.md`).
2.  Run the ingestion script:
    ```bash
    python src/ingest.py data/mock_chat_history.json
    ```

### 2. Run the Agent
Start a chat session with the memory-enabled agent:

```bash
python src/main.py
```

## Architecture

*   **`ThreadManager`**: Monitors conversation flow. detecting timeouts (default 1 hour) to segment "episodes".
*   **`FactExtractor`**: Analyze threads to extract atomic facts ("User likes X").
*   **`FactReconciler`**: Merges new facts with the existing knowledge graph, handling updates and deletions.
*   **`ContextEngine`**: Retrieves relevant memories using Vector Search + Recency + Importance.
*   **`MemoryStore`**: SQLite database managing `threads` and `facts`.

## License

MIT
