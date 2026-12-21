#!/bin/sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh ci/source.sh "$work"
file=$(find "$work" -name '*.tar.gz')
cp "$file" "$file.orig"
printf 'changed' >> "$file"
if sh ci/verify.sh "$work"; then exit 1; fi
mv "$file.orig" "$file"
printf 'invalid' > "$work/SHA256SUMS-src.asc"
if sh ci/verify.sh "$work"; then exit 1; fi
