#!/usr/bin/env bash
set -euo pipefail
frontend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
project_dir="$(dirname -- "$frontend_dir")"
profile="$project_dir/.venv/runtime.environments.local.json"
if [[ ! -f "$profile" ]]; then
  printf '%s\n' 'Missing project runtime profile: .venv/runtime.environments.local.json' >&2
  exit 1
fi
# bootstrap only reads the project profile; the service uses the registered Conda interpreter.
interpreter="$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["environments"]["route-prep"]["python"])' "$profile")"
if [[ ! -x "$interpreter" ]]; then
  printf '%s\n' 'Registered routing interpreter is unavailable.' >&2
  exit 1
fi
unset PYTHONHOME PYTHONPATH PROJ_LIB LD_LIBRARY_PATH
export PYTHONNOUSERSITE=1
export PROJ_DATA="$(dirname -- "$(dirname -- "$interpreter")")/share/proj"
export GDAL_DATA="$(dirname -- "$(dirname -- "$interpreter")")/share/gdal"
exec "$interpreter" "$frontend_dir/server.py" "$@"
