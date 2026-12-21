#!/bin/sh
set -eu
. ./upstream.lock
key=$PWD/keys/release.asc
printf '%s  %s\n' cd64419977f29d9bdab2bc2cd8c56a36f9768603f88b3f580c92ffc1a09e618b "$key" | sha256sum -c -
cd "$1"
signer=$(sqv --keyring "$key" SHA256SUMS-src.asc SHA256SUMS-src)
test "$signer" = FC12214499FCC7BA1CFF6CDC0312384E3A73940B
line="$SHA256  3proxy-$VERSION.tar.gz"
grep -Fxq "$line" SHA256SUMS-src
printf '%s\n' "$line" | sha256sum -c -
