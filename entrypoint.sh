#!/bin/sh
set -eu
config=/etc/3proxy.cfg
if ! [ -f "$config" ] || ! [ -r "$config" ] || ! [ -s "$config" ]; then
    printf 'A readable, non-empty %s is required.\n' "$config" >&2
    exit 78
fi
exec /usr/local/bin/3proxy "$config"
