#!/bin/sh
# Install the pinned liboqs interoperability reference into an explicit prefix.
set -eu
prefix=${1:?installation prefix required}
temp_root=$(cd -- "${TMPDIR:-/tmp}" && pwd -P)
source_dir=$(mktemp -d "$temp_root/aimer-liboqs.XXXXXX")
cleanup() {
    case "$source_dir" in "$temp_root"/aimer-liboqs.??????) rm -rf -- "$source_dir" ;; esac
}
trap cleanup EXIT
set --
case "$(uname -s)" in
    MINGW*|MSYS*)
        prefix=$(cygpath -am "$prefix")
        # CMake expects a literal, semicolon-separated list of algorithms.
        export MSYS2_ARG_CONV_EXCL='-D'
        set -- -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=ON -DOQS_USE_OPENSSL=OFF
        ;;
esac
revision=5a1a854b0dc9f2141bdc771c555ee60c37950183
git -C "$source_dir" init -q
git -C "$source_dir" fetch -q --depth=1 https://github.com/open-quantum-safe/liboqs.git "$revision"
git -C "$source_dir" checkout -q --detach FETCH_HEAD
test "$(git -C "$source_dir" rev-parse HEAD)" = "$revision"
cmake -S "$source_dir" -B "$source_dir/build" -GNinja -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_SHARED_LIBS=ON -DOQS_BUILD_ONLY_LIB=ON -DOQS_DIST_BUILD=ON \
    '-DOQS_MINIMAL_BUILD=KEM_ml_kem_768;SIG_ml_dsa_65' \
    -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_INSTALL_PREFIX="$prefix" "$@"
cmake --build "$source_dir/build" --parallel 2
cmake --install "$source_dir/build"
if [ -f "$prefix/bin/liboqs.dll" ] && [ ! -f "$prefix/bin/oqs.dll" ]; then
    # Also provide the MSVC filename when MinGW prefixes the DLL with "lib".
    cp -- "$prefix/bin/liboqs.dll" "$prefix/bin/oqs.dll"
fi
