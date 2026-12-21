#!/usr/bin/env bash
set -euo pipefail
docker run -d --name lab-registry -p 127.0.0.1:5000:5000 registry:2@sha256:a3d8aaa63ed8681a604f1dea0aa03f100d5895b6a58ace528858a7b332415373
base=ghcr.io/no9821nda/3proxy@sha256:e9dac3cfe1ba07c683c478ace19e049dc4752a322ec09a7e950b6a21a264f809
docker pull "$base"
docker tag "$base" debian-ref
rc=0
for target in alpine minimal; do
  for tls in true false; do
    image="$target-$tls"
    docker buildx build --platform linux/amd64 --provenance=false --load -f lab/Dockerfile --target "$target" --build-arg TLS="$tls" -t "$image" . || rc=1
  done
done
for image in debian-ref alpine-true alpine-false minimal-true minimal-false; do
  docker tag "$image" "127.0.0.1:5000/$image" || { rc=1; continue; }
  docker push "127.0.0.1:5000/$image" || rc=1
  python3 lab/measure.py "$image" || rc=1
  python3 tests/runtime.py "$image" && echo "AUTH $image passed" || rc=1
  python3 lab/probe.py "$image" || rc=1
done
exit "$rc"
