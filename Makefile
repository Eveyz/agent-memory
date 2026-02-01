install:
	pip install -e ".[dev]"

run:
	python -m agent_memory.main

ingest:
	python -m agent_memory.ingest data/mock_chat_history.json

test-ingest-antifact:
	python -m agent_memory.ingest data/mock_anti_fact.json

test:
	pytest tests/ -v

lint:
	ruff check src/ tests/

typecheck:
	mypy src/agent_memory

clean:
	rm -rf build dist *.egg-info
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -delete

clean-db:
	rm -f memory_agent.db
