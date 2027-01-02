#!/usr/bin/env bash
# Run inside the same pinned environment for the Python extension and CLI baseline.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH="$PWD/.venv/bin:$PATH"
build="$PWD/.build"
ROOT="$build/bloodshot"
export WGPU_HOME="$build/wgpu"
export BLOOD="$ROOT/.toolchain/blood-0.0.30-c28f09053/bin/blood"
export BLOOD_JOBS="${BLOOD_JOBS:-3}" BLOOD_CPU=generic BLOOD_OFFLINE=1
export TMPDIR="$build/tmp" FIBRIN_CACHE_DIR="$build/cache"
mkdir -p "$TMPDIR" "$FIBRIN_CACHE_DIR" "$PWD/dist"
chmod 700 "$FIBRIN_CACHE_DIR"
export SOURCE_DATE_EPOCH="$(git -C "$ROOT" show -s --format=%ct HEAD)"
export BLOOD_CC=clang
# shellcheck source=/dev/null
source "$ROOT/scripts/lib/wgpu.sh"
bs_setup_linux_wgpu
printf -v CC '%q' "$BLOOD_CC"
export CC
case "${1:-wheel}" in
    wheel)
        fibrin build --release --offline --sdist --validate -o "$PWD/dist" "$build/workspace"
        ;;
    cli)
        cd "$ROOT"
        "$BLOOD" --db "$build/cli-store" build bloodshot.celadon.main --release -o "$build/celadon"
        ;;
    verify)
        export VIRTUAL_ENV="$PWD/.venv"
        env -u DISPLAY BLOODSHOT_TRACE=cpu BLOODSHOT_SPP=2 BLOODSHOT_CLI="$build/celadon" \
            fibrin verify "$build/workspace" -k 'pyshot.' --binding frame_to_ns --offline --release
        ;;
    check-sdist)
        project="$(mktemp -d "$build/rebuild.XXXXXXXX")"
        trap 'rm -rf -- "$project"' EXIT
        tar -xzf dist/bloodshot_python-0.1.0.tar.gz -C "$project" --strip-components=1
        python -m build --wheel --no-isolation -o "$project/dist" "$project"
        uv venv --quiet --python "$(command -v python)" "$project/env"
        uv pip install --quiet --no-index --python "$project/env/bin/python" "$project"/dist/*.whl
        cd "$project"
        env -u DISPLAY BLOODSHOT_TRACE=cpu BLOODSHOT_SPP=1 "$project/env/bin/python" -I -c \
          'import bloodshot; assert bloodshot.frame_to_ns(57) == 950_000_000; bloodshot.still("proof.png", width=160, height=90)'
        test -s proof.png
        ;;
    *) echo "usage: $0 {wheel|cli|check-sdist|verify}" >&2; exit 2 ;;
esac
