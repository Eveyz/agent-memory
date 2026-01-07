install:
	pip install -e .

run:
	python -m agent_memory.main

ingest:
	python -m agent_memory.ingest data/mock_chat_history.json

test-ingest-antifact:
	python -m agent_memory.ingest data/mock_anti_fact.json

clean:
	rm -rf build dist *.egg-info
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -delete
