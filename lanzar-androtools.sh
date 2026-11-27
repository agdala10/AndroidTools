#!/usr/bin/env bash
# Lanzador gráfico de Androtools
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$DIR/androtools_gui.py" "$@"
