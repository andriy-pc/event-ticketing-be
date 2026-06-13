#!/bin/bash
set -euo pipefail

script_dir="$(cd "$(dirname "$0")" && pwd)"

if [ -e "$script_dir/../.venv/bin/activate" ]; then
  source "$script_dir/../.venv/bin/activate"
fi

echo "Checking formatting..."
ruff format --check "$script_dir/.."

echo "Checking lint rules..."
ruff check "$script_dir/.."

echo "Type checking..."
mypy \
  --config-file "$script_dir/../pyproject.toml" \
  --cache-dir "$script_dir/../.mypy_cache" \
  "$script_dir/.."
