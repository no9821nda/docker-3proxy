# 3proxy for Docker

A Linux AMD64 image built on Alpine 3.25 with musl and OpenSSL from [signed 3proxy releases](https://github.com/3proxy/3proxy/releases). The unprivileged process reads `/etc/3proxy.cfg` and runs in the foreground. No default accounts or configuration are installed.

## Run with Compose

For a standalone deployment, download [docker-compose.yml](examples/docker-compose.yml) and place your `3proxy.cfg` beside it. Do not start Compose in `examples/` with the public placeholder password. The repository root uses the equivalent `compose.yaml`.

**Before starting:** Linux host networking replaces the previous loopback-only port mapping. With no `internal` directive, `socks -p27005` listens on all IPv4 interfaces. Restrict inbound TCP 27005 and dynamic UDP relay ports to trusted client addresses or a VPN. SOCKS5 does not encrypt credentials. For local access only, use `socks -i127.0.0.1 -p27005`.

Authenticated clients can use TCP CONNECT and UDP ASSOCIATE on all destination ports except where the destination ACL blocks access. Review the blocked networks for your environment. UDP requires client support and a reachable relay address and port; forwarding UDP 27005 alone is insufficient.

No registry login is required. Generate a unique password before starting:

```sh
docker pull ghcr.io/no9821nda/3proxy:latest
git clone https://github.com/no9821nda/docker-3proxy.git
cd docker-3proxy
umask 077
sed "s/REPLACE_WITH_RANDOM_HEX/$(openssl rand -hex 24)/" examples/3proxy.cfg > 3proxy.cfg
sudo chown 65532:65532 3proxy.cfg
docker compose up -d
docker compose logs proxy
```

The generated password is in the `users` line of `3proxy.cfg`. Protect this file. For rootless engines, grant read access to the mapped container UID instead. Never use the template unchanged.

For an existing configuration, mount it read-only at `/etc/3proxy.cfg`, omit `daemon`, and use `log` for stdout. Check that the host port is free. Missing, empty or unreadable files cause exit 78. Optional shared plugins are not bundled.

## Build and test locally

```sh
docker build --platform linux/amd64 -t proxy:test .
python3 tests/runtime.py proxy:test
```

The test uses Linux host networking, loopback TCP port 27005, curl, and an ephemeral HTTP origin. Run on a disposable Linux host. `sh tests/source.sh` additionally checks tamper detection with `sqv` and curl.

## Maintenance

[Check upstream releases](https://github.com/no9821nda/docker-3proxy/actions/workflows/update.yml) runs daily at 05:17 UTC and can also be started manually on `main`. It compares the stable 3proxy release, Alpine AMD64 base digest and Debian verification-stage digest with the pinned inputs and checks the public GHCR tags. Matching tags and unchanged inputs require no build or publication.

For a new release or base digest, Actions builds from verified sources, runs the runtime tests and blocks fixed HIGH or CRITICAL findings. A separate job rechecks the tested pins and commits only `Dockerfile` and `upstream.lock` to `main`. The publisher checks the branch tip and uploads the tested image under a new revision. It verifies anonymous access and runtime behavior before updating the version and `latest` aliases. Interrupted promotions can resume by digest after checking the pins label, tests and scan. Existing revision tags are never overwritten.

Ordinary pushes and pull requests run checks only. Check Actions for failures, including signing key changes. On public repositories GitHub can disable schedules after 60 days without repository activity. Server deployments remain manual: `docker compose pull && docker compose up -d`. To roll back, set `image` to a previously verified `ghcr.io/no9821nda/3proxy@sha256:...` digest and run `docker compose up -d`.

The release certificate fingerprint is `FC12214499FCC7BA1CFF6CDC0312384E3A73940B`. Verify any key rotation against the [upstream policy](https://github.com/3proxy/3proxy/blob/master/SECURITY.md). Upstream copyright and license notices are installed under `/usr/share/doc/3proxy/`.
