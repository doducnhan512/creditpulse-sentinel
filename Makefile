.PHONY: setup test lint
setup:
	pip install -r requirements.txt
test:
	python -m pytest -q
lint:
	ruff check .

.PHONY: tier1
tier1:
	python eval/tier1_eval.py
