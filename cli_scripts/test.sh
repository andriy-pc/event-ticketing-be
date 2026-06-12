#!/bin/bash
set -euo pipefail

min_coverage=80

script_dir="$(cd "$(dirname "$0")" && pwd)"

if [ -e "$script_dir/../.venv/bin/activate" ]; then
  source "$script_dir/../.venv/bin/activate"
fi


echo -e "\nRunning tests"
cd "$script_dir/.." && \
  pytest tests -svv \
  --disable-warnings \
  --cov-fail-under=$min_coverage \
  --cov="$script_dir/../." \
  --cov-config="$script_dir/../pyproject.toml"

echo -e "\nXML coverage report"
cd "$script_dir/.." && \
  coverage xml

echo -e "\nHTML coverage report"
cd "$script_dir/.." && \
  coverage html
