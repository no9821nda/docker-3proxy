# 3proxy for Docker

A Linux AMD64 image built on Alpine 3.25 with musl and OpenSSL from [signed 3proxy releases](https://github.com/3proxy/3proxy/releases). The unprivileged process reads `/etc/3proxy.cfg` and runs in the foreground. No default accounts or configuration are installed.

## Run with Compose

Use [docker-compose.yml](examples/docker-compose.yml), [3proxy.cfg](examples/3proxy.cfg) and the [access directory](examples/access/) together. The root `compose.yaml` is equivalent. Keep live files outside `examples/`; the sample has no active accounts.

**Before starting:** Linux host networking replaces the previous loopback-only port mapping. With no `internal` directive, `socks -p27005` listens on all IPv4 interfaces. Restrict inbound TCP 27005 and dynamic UDP relay ports to trusted client addresses or a VPN. SOCKS5 does not encrypt credentials. For local access only, use `socks -i127.0.0.1 -p27005`.

Authenticated clients can use TCP CONNECT and UDP ASSOCIATE on all destination ports except where the destination ACL blocks access. Review the blocked networks for your environment. UDP requires client support and a reachable relay address and port; forwarding UDP 27005 alone is insufficient.

No registry login is required. Generate a unique password before starting:

```sh
docker pull ghcr.io/no9821nda/3proxy:latest
git clone https://github.com/no9821nda/docker-3proxy.git
cd docker-3proxy
umask 077
mkdir access && cp examples/3proxy.cfg . && cp examples/access/blocked.cfg access/
password=$(openssl rand -hex 24) && printf 'users proxyuser:CL:%s\n' "$password" > access/users.cfg
unset password
sudo chown 65532:65532 3proxy.cfg access access/*.cfg
docker compose up -d
docker compose logs proxy
```

The password is in `access/users.cfg`. Restrict access to trusted administrators: both included files are executable 3proxy configuration. For rootless engines use the mapped UID. Keep the directory traversable and both files readable by the proxy (for example 0700 and 0600, owned by UID 65532). Never commit live credentials.

## Manage accounts without restarting Docker

- `access/users.cfg`: add one `users NAME:CL:PASSWORD` directive per account. Use unique random hex passwords. Remove the entire line to delete an account.
- `access/blocked.cfg`: add `deny alice` on its own line to suspend `alice`. Comment it out as `# deny alice` to restore access. Do not remove the file. The deny rules precede the general allow rule.
- 3proxy checks file size and modification time once per minute and reloads the configuration on change. Replace complete files atomically inside `access/`, preserving permissions and updating the modification time. The directory mount makes replacements visible. Check `docker compose logs proxy` and test a new connection. Invalid configuration can interrupt service. Do not rely on a reload to terminate existing sessions.

### Migrate from a single configuration file

Back up the old files securely. Keep your existing port, credentials and custom ACLs. Move the `users` directives into `access/users.cfg`, create `access/blocked.cfg` from the sample and copy the two `monitor` and two `include` directives from the example in the same order. Add the read-only `./access` directory mount shown in Compose. Recreate once with `docker compose up -d --force-recreate proxy` (disconnects active clients). Only the two access files are monitored; recreate after changing the separately mounted main configuration.

For an existing configuration, mount it read-only at `/etc/3proxy.cfg`, omit `daemon`, and use `log` for stdout. Check that the host port is free. A missing, empty or unreadable main file causes exit 78. Optional shared plugins are not bundled.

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
