.PHONY: help venv install load api dashboard fmt

help:
	@echo "SalesIQ commands:"
	@echo "  make venv       - create .venv"
	@echo "  make install    - install requirements"
	@echo "  make load       - create schema + load CSV into MySQL"
	@echo "  make api        - run FastAPI (reload)"
	@echo "  make dashboard  - run Streamlit dashboard"

venv:
	python -m venv .venv
	@echo "Activate with: source .venv/bin/activate"

install:
	python -m pip install --upgrade pip
	pip install -r requirements.txt

load:
	python main.py load

api:
	python main.py api

dashboard:
	python main.py dashboard

