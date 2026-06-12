install:
	@echo "Install dependencies"
	uv sync --all-groups

format:
	@echo "Formatting and types checking..."
	@unsafe_fixes=1 ./cli_scripts/ruff.sh

test:
	@make format
	@echo "Run tests"
	@./cli_scripts/test.sh

run:
	uvicorn main:app --host 0.0.0.0 --port 8080 --reload
