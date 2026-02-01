# Contributing to Agent Memory

Thank you for your interest in contributing to Agent Memory! This document provides guidelines and instructions for contributing.

## Getting Started

### Prerequisites

- Python 3.9 or higher
- pip or another package manager
- Git

### Setting Up Development Environment

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/yourusername/agent-memory.git
   cd agent-memory
   ```

3. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

4. Install dependencies:
   ```bash
   pip install -e ".[dev]"
   ```

## Development Workflow

### Code Style

We use the following tools to maintain code quality:

- **Ruff** for linting and formatting
- **MyPy** for type checking
- **Pytest** for testing

Before submitting a pull request, ensure your code passes all checks:

```bash
# Run linting
ruff check src/ tests/

# Run type checking
mypy src/agent_memory

# Run tests
pytest tests/ --cov=src/agent_memory
```

### Making Changes

1. Create a new branch for your feature or bugfix:
   ```bash
   git checkout -b feature/my-feature
   ```

2. Make your changes following the existing code style

3. Add tests for new functionality
   - Tests should be placed in the `tests/` directory
   - Use descriptive test names

4. Ensure all tests pass:
   ```bash
   pytest tests/
   ```

5. Commit your changes:
   ```bash
   git add .
   git commit -m "Description of changes"
   ```

6. Push to your fork and create a pull request

## Project Structure

```
agent-memory/
├── src/
│   └── agent_memory/
│       ├── __init__.py          # Public API exports
│       ├── config.py            # Configuration management
│       ├── logger.py            # Logging setup
│       ├── validation.py        # Input validation
│       ├── llm_client.py       # LLM API client
│       ├── memory_store.py      # Database operations
│       ├── thread_manager.py    # Conversation thread management
│       ├── fact_extractor.py    # Fact extraction logic
│       ├── fact_reconciler.py  # Fact reconciliation logic
│       ├── context_engine.py    # Context retrieval
│       ├── ingest.py           # Data ingestion
│       └── main.py            # Main agent interface
├── tests/                    # Test files
├── data/                     # Sample data files
├── .github/workflows/         # CI/CD workflows
└── pyproject.toml           # Project configuration
```

## Coding Standards

### Python

- Use type hints for function signatures
- Follow PEP 8 style guide
- Write docstrings for all public functions and classes
- Keep functions focused and concise

### Documentation

- Docstrings should follow the Google style or NumPy style
- Include parameter and return value descriptions
- Add examples for complex functionality

## Testing

- Write tests for all new features
- Aim for high test coverage
- Use pytest fixtures for common test setup
- Test both success and error cases

## Pull Request Guidelines

1. **Title**: Use a clear, descriptive title
   - Good: "Add support for custom embedding models"
   - Bad: "Fix stuff"

2. **Description**: Explain the what, why, and how
   - What changes were made?
   - Why are they needed?
   - How were they tested?

3. **Checks**: Ensure all CI checks pass
   - Tests should pass
   - Linting should pass
   - Type checking should pass

4. **Review**: Address feedback from maintainers

## Issues

If you find a bug or have a feature request:

1. Check existing issues to avoid duplicates
2. Create a new issue with:
   - Clear title and description
   - Steps to reproduce (for bugs)
   - Expected vs actual behavior
   - Environment information (Python version, OS, etc.)

## Questions?

Feel free to open an issue with the "question" label for any questions about the project.

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
