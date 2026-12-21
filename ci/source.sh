#!/bin/sh
set -eu
. ./upstream.lock
for name in SHA256SUMS-src SHA256SUMS-src.asc "3proxy-$VERSION.tar.gz"; do
    curl -fsSL --retry 3 --max-time 120 --proto '=https' -o "$1/$name" \
        "https://github.com/3proxy/3proxy/releases/download/$VERSION/$name"
done
sh ci/verify.sh "$1"
