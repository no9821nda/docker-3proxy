#!/usr/bin/env bash
set -euo pipefail
source upstream.lock
image=ghcr.io/no9821nda/3proxy
revision=$VERSION-r$REVISION
check_tip() {
    test "$(gh api "repos/$GITHUB_REPOSITORY/commits/main" --jq .sha)" = "${RELEASE_SHA:?}"
}
check_tip
printf '%s' "$GH_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
trap 'docker logout ghcr.io; rm -rf "$anonymous"' EXIT
anonymous=$(mktemp -d)
state=$(python3 ci/release.py)
if grep -qx 'mode=build' <<< "$state"; then
    docker tag proxy:test "$image:$revision"
    docker push "$image:$revision"
fi
for attempt in {1..12}; do
    if docker --config "$anonymous" pull "$image:$revision"; then break; fi
    printf 'Set the GHCR package visibility to Public.\n'
    sleep 15
done
verify() {
    docker --config "$anonymous" pull "$image:$1"
    test "$(docker image inspect -f '{{.Id}}' "$image:$1")" = "$(docker image inspect -f '{{.Id}}' proxy:test)"
}
verify "$revision"
python3 tests/runtime.py "$image:$revision"
for tag in "$VERSION" latest; do
    check_tip
    docker tag proxy:test "$image:$tag"
    docker push "$image:$tag"
    verify "$tag"
done
state=$(python3 ci/release.py)
grep -qx 'mode=skip' <<< "$state"
