#!/bin/sh
# Install the pinned native backend for liboqs-python into an explicit prefix.
set -eu
prefix=${1:?installation prefix required}
source_dir=$(mktemp -d)
trap 'rm -rf -- "$source_dir"' EXIT
revision=5a1a854b0dc9f2141bdc771c555ee60c37950183
git -C "$source_dir" init -q
git -C "$source_dir" fetch -q --depth=1 https://github.com/open-quantum-safe/liboqs.git "$revision"
git -C "$source_dir" checkout -q --detach FETCH_HEAD
test "$(git -C "$source_dir" rev-parse HEAD)" = "$revision"
cmake -S "$source_dir" -B "$source_dir/build" -GNinja -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_SHARED_LIBS=ON -DOQS_BUILD_ONLY_LIB=ON -DOQS_DIST_BUILD=ON \
    '-DOQS_MINIMAL_BUILD=KEM_ml_kem_768;SIG_ml_dsa_65' \
    -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_INSTALL_PREFIX="$prefix"
cmake --build "$source_dir/build" --parallel 2
cmake --install "$source_dir/build"
