#!/bin/bash
set -euo pipefail

script_dir="$(cd "$(dirname "$0")" && pwd)"

if [ -e "$script_dir/../.venv/bin/activate" ]; then
  source "$script_dir/../.venv/bin/activate"
fi

ruff format --check \
  "$script_dir/.."


ruff check --fix \
  ${unsafe_fixes+--unsafe-fixes} \
  "$script_dir/.."

# Type checking
mypy \
  --config-file "$script_dir/../pyproject.toml" \
  --cache-dir "$script_dir/../.mypy_cache" \
  "$script_dir/.."
