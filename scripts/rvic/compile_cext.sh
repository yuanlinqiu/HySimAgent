#!/bin/bash
# =========================================================================== #
# compile_cext.sh: compile the RVIC C convolution extension.
#
# Build src/rvic/clib/rvic_convolution.c as a shared library in the project root.
#
# Usage:
#   bash scripts/rvic/compile_cext.sh
# =========================================================================== #
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJ_ROOT="$(dirname "$(dirname "$SCRIPT_DIR")")"

# Read the Python extension suffix, e.g. .cpython-312-x86_64-linux-gnu.so.
EXT_SUFFIX=$(python -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))")
if [[ -z "$EXT_SUFFIX" ]]; then
    echo "[ERROR] Cannot read Python EXT_SUFFIX; activate the required Conda environment"
    exit 1
fi

SRC="${PROJ_ROOT}/src/rvic/clib/rvic_convolution.c"
OUT="${PROJ_ROOT}/rvic_convolution${EXT_SUFFIX}"

if [[ ! -f "$SRC" ]]; then
    echo "[ERROR] C source file does not exist: $SRC"
    exit 1
fi

choose_compiler() {
    if [[ -n "${CC:-}" ]]; then
        if command -v "$CC" >/dev/null 2>&1; then
            echo "$CC"
            return 0
        fi
        echo "[ERROR] CC is set but not found on PATH: $CC" >&2
        return 1
    fi

    local candidate
    for candidate in gcc x86_64-conda-linux-gnu-gcc cc; do
        if command -v "$candidate" >/dev/null 2>&1; then
            echo "$candidate"
            return 0
        fi
    done
    echo "[ERROR] No C compiler found; install gcc or set CC=/path/to/compiler" >&2
    return 1
}

COMPILER="$(choose_compiler)"

echo "[INFO] Compiling the C extension..."
echo "  Source: $SRC"
echo "  Output:   $OUT"
echo "  Suffix:   $EXT_SUFFIX"
echo "  Compiler: $COMPILER"

"$COMPILER" -shared -fPIC -O2 -o "$OUT" "$SRC"

if [[ $? -eq 0 ]] && [[ -f "$OUT" ]]; then
    echo "[OK] Compilation succeeded: $OUT"
    ls -la "$OUT"
else
    echo "[ERROR] Compilation failed"
    exit 1
fi

# Verify that the extension loads.
echo "[INFO] Verifying C extension loading..."
python -c "from rvic.core.convolution_wrapper import rvic_convolve; print('[OK] C extension loaded successfully')"
