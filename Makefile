.PHONY: install dev test clean lint fmt

install:
	pip install -e .

dev:
	pip install -e ".[full]"

test:
	python -m pytest tests/ -v

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name *.egg-info -exec rm -rf {} +
	rm -rf build/ dist/

lint:
	python -m flake8 voicecompanion/

fmt:
	python -m black voicecompanion/

status:
	voicecompanion status

web:
	voicecompanion start --mode web

interactive:
	voicecompanion start --mode interactive
