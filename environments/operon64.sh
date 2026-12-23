#!/usr/bin/env bash
# Install double-precision Operon in the active virtual environment.
set -euo pipefail
scratch=$(mktemp -d)
echo "Build directory: $scratch"
mkdir -p "$scratch"/{source/dependencies,prefix,steps,wheels,site}
p="$scratch"
python=$(command -v python)
export CMAKE_PREFIX_PATH="$scratch/prefix"
export CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-2}"
curl -fLsS --retry 3 "https://codeload.github.com/AriaFallah/csv-parser/tar.gz/4965c9f320d157c15bc1f5a6243de116a4caf101" -o "$p/source/dependencies/AriaCsvParser.tar"
curl -fLsS --retry 3 "https://gitlab.com/libeigen/eigen/-/archive/3.4.0/eigen-3.4.0.tar.gz" -o "$p/source/dependencies/Eigen3.tar"
curl -fLsS --retry 3 "https://codeload.github.com/jfalcou/eve/tar.gz/2cb833a3e0abfe25b78ec6cff51a9b50a9da49a7" -o "$p/source/dependencies/eve.tar"
curl -fLsS --retry 3 "https://codeload.github.com/foolnotion/fluky/tar.gz/19320e7499cf0958268dc11fec28a6e41ac332e4" -o "$p/source/dependencies/fluky.tar"
curl -fLsS --retry 3 "https://codeload.github.com/heal-research/vstat/tar.gz/cd753d0467ccc96389fb969551eccceca97f38d1" -o "$p/source/dependencies/vstat.tar"
curl -fLsS --retry 3 "https://codeload.github.com/fastfloat/fast_float/tar.gz/50a80a73ab2ab256ba1c3bf86923ddd8b4202bc7" -o "$p/source/dependencies/FastFloat.tar"
curl -fLsS --retry 3 "https://codeload.github.com/foolnotion/pratt-parser-calculator/tar.gz/2e0b13615c6ff1fb6381c0ac87796932b326bc89" -o "$p/source/dependencies/pratt-parser.tar"
curl -fLsS --retry 3 "https://codeload.github.com/martinus/unordered_dense/tar.gz/v4.5.0" -o "$p/source/dependencies/unordered_dense.tar"
curl -fLsS --retry 3 "https://codeload.github.com/Morwenn/cpp-sort/tar.gz/1.17.0" -o "$p/source/dependencies/cpp-sort.tar"
curl -fLsS --retry 3 "https://codeload.github.com/fmtlib/fmt/tar.gz/12.1.0" -o "$p/source/dependencies/fmt.tar"
curl -fLsS --retry 3 "https://codeload.github.com/microsoft/GSL/tar.gz/v4.2.0" -o "$p/source/dependencies/Microsoft.GSL.tar"
curl -fLsS --retry 3 "https://codeload.github.com/TartanLlama/expected/tar.gz/v1.3.1" -o "$p/source/dependencies/tl-expected.tar"
curl -fLsS --retry 3 "https://codeload.github.com/foolnotion/lbfgs/tar.gz/a9b2a47da72a5544c8766d73bb1ef4e8d5550ca3" -o "$p/source/dependencies/lbfgs.tar"
curl -fLsS --retry 3 "https://codeload.github.com/taskflow/taskflow/tar.gz/v3.9.0" -o "$p/source/dependencies/Taskflow.tar"
curl -fLsS --retry 3 "https://codeload.github.com/kokkos/mdspan/tar.gz/0e6a69dfe045acbb623003588a4aff844ea4b276" -o "$p/source/dependencies/mdspan.tar"
curl -fLsS --retry 3 "https://codeload.github.com/jeremy-rifkin/cpptrace/tar.gz/v1.0.4" -o "$p/source/dependencies/cpptrace.tar"
curl -fLsS --retry 3 "https://codeload.github.com/jeremy-rifkin/libassert/tar.gz/v2.2.1" -o "$p/source/dependencies/libassert.tar"
curl -fLsS --retry 3 "https://codeload.github.com/Cyan4973/xxHash/tar.gz/7aee8d0a341bb574f7c139c769e1db115b42cc3c" -o "$p/source/dependencies/xxHash.tar"
curl -fLsS --retry 3 "https://codeload.github.com/heal-research/operon/tar.gz/5a1c93769ca89a34c9a4fdc8948eecb413ae1f15" -o "$p/source/operon.tar.gz"
curl -fLsS --retry 3 "https://codeload.github.com/heal-research/pyoperon/tar.gz/refs/tags/v0.6.1" -o "$p/source/pyoperon.tar.gz"
common=(-DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$scratch/prefix" -DCMAKE_POSITION_INDEPENDENT_CODE=ON -DBUILD_TESTING=OFF -DBUILD_EXAMPLES=OFF)
order=(AriaCsvParser Eigen3 eve fluky vstat FastFloat pratt-parser unordered_dense cpp-sort fmt Microsoft.GSL tl-expected lbfgs Taskflow mdspan cpptrace libassert xxHash operon)
for dep in "${order[@]}"; do
    if [[ -e "$scratch/steps/$dep" ]]; then continue; fi
    source="$scratch/src/$dep"
    mkdir -p "$source"
    archive="$p/source/dependencies/$dep.tar"
    if [[ "$dep" == operon ]]; then archive="$p/source/operon.tar.gz"; fi
    tar -xf "$archive" --strip-components=1 -C "$source"
    custom=()
    case "$dep" in
        Eigen3) custom=(-DEIGEN_BUILD_DOC=OFF -DEIGEN_BUILD_TESTING=OFF) ;;
        vstat) custom=(-DCPM_USE_LOCAL_PACKAGES=ON) ;;
        FastFloat) custom=(-DFASTFLOAT_TEST=OFF) ;;
        fmt) custom=(-DFMT_TEST=OFF -DBUILD_SHARED_LIBS=OFF) ;;
        Microsoft.GSL) custom=(-DGSL_INSTALL=1 -DGSL_TEST=0) ;;
        Taskflow) custom=(-DTF_BUILD_EXAMPLES=OFF -DTF_BUILD_TESTS=OFF) ;;
        mdspan) custom=(-DCMAKE_CXX_STANDARD=20 -DMDSPAN_CXX_STANDARD=20 -DMDSPAN_ENABLE_TESTS=OFF -DMDSPAN_ENABLE_BENCHMARKS=OFF) ;;
        cpptrace) custom=(-DCPPTRACE_USE_EXTERNAL_ZSTD=0 -DCPPTRACE_GET_SYMBOLS_WITH_LIBDWARF=0 -DCPPTRACE_GET_SYMBOLS_WITH_LIBDL=ON -DBUILD_SHARED_LIBS=OFF) ;;
        libassert) custom=(-DLIBASSERT_USE_EXTERNAL_CPPTRACE=1 -DBUILD_SHARED_LIBS=OFF -DCMAKE_CXX_FLAGS=-fPIC) ;;
        xxHash) source="$source/build/cmake" ;;
        operon)
            custom=(-DUSE_SINGLE_PRECISION=OFF -DBUILD_CLI_PROGRAMS=OFF -DBUILD_SHARED_LIBS=OFF
                    "-DCMAKE_CXX_FLAGS=-fsized-deallocation -fno-math-errno -march=x86-64-v3")
            ;;
    esac
    printf '%s DEPENDENCY %s\n' "$(date -Is)" "$dep"
    build="$scratch/build-$dep"
    cmake -G Ninja -S "$source" -B "$build" "${common[@]}" "${custom[@]}" > "$scratch/$dep.log" 2>&1 &&
        cmake --build "$build" >> "$scratch/$dep.log" 2>&1 &&
        cmake --install "$build" >> "$scratch/$dep.log" 2>&1 ||
        { tail -n 110 "$scratch/$dep.log"; exit 1; }
    touch "$scratch/steps/$dep"
done
grep '^USE_SINGLE_PRECISION:' "$scratch/build-operon/CMakeCache.txt"
mkdir -p "$scratch/src/pyoperon"
tar -xf "$p/source/pyoperon.tar.gz" --strip-components=1 -C "$scratch/src/pyoperon"
export CXXFLAGS="-fsized-deallocation -fno-math-errno -march=x86-64-v3"
printf '%s PYOPERON_WHEEL\n' "$(date -Is)"
"$python" -m pip --disable-pip-version-check wheel --no-deps --no-build-isolation --no-index     --wheel-dir "$scratch/wheels" "$scratch/src/pyoperon" > "$scratch/bindings.log" 2>&1 ||
    { tail -n 110 "$scratch/bindings.log"; exit 1; }
wheel=$(find "$scratch/wheels" -maxdepth 1 -name 'pyoperon-0.6.1-*.whl' -print -quit)
"$python" -m pip --disable-pip-version-check install --no-index --no-deps --target "$scratch/site" "$wheel"
PYTHONPATH="$scratch/site" "$python" - "$scratch/site" <<'PY'
from importlib.metadata import version
from pathlib import Path
import sys
import numpy as np
import pyoperon
from pyoperon.sklearn import SymbolicRegressor
assert Path(pyoperon.__file__).resolve().is_relative_to(Path(sys.argv[1]))
assert version("pyoperon") == "0.6.1"
X = np.linspace(0.5, 2, 48, dtype=np.float64).reshape(-1, 1)
y = X[:, 0] ** 2
model = SymbolicRegressor(max_time=1, generations=1000000, objectives=["mse", "length"],
                          optimizer_iterations=10, random_state=17, n_threads=1).fit(X, y)
prediction = model.predict(X)
assert prediction.dtype == np.float64
assert np.isfinite(prediction).all()
print("NATIVE_FLOAT64_OK", pyoperon.__file__, prediction.dtype, flush=True)
PY

"$python" -m pip install --no-deps --force-reinstall "$wheel"
