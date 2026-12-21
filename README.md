# 3proxy for Docker

A Linux AMD64 image built from [signed 3proxy releases](https://github.com/3proxy/3proxy/releases). The unprivileged process reads `/etc/3proxy.cfg` and runs in the foreground. No default accounts or configuration are installed.

## Run with Compose

Once the first public release is available, no registry login is needed:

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

The generated password is in the `users` line of `3proxy.cfg`. Protect this file. For rootless engines, grant read access to the mapped container UID instead. Never use the template unchanged. The example binds the host port to loopback, uses SOCKS5 authentication, and restricts TCP CONNECT to ports 80 and 443. Review destination ACLs for your network. SOCKS5 does not encrypt credentials; use a trusted tunnel for remote access.

For an existing configuration, mount it read-only at `/etc/3proxy.cfg`, omit `daemon`, and use `log` for stdout. Match the published port to the listener. Missing, empty or unreadable files cause exit 78. Optional shared plugins are not bundled.

## Build and test locally

```sh
docker build --platform linux/amd64 -t proxy:test .
python3 tests/runtime.py proxy:test
```

The test uses Linux host networking, loopback TCP port 27005, curl, and an ephemeral HTTP origin. Run on a disposable Linux host. `sh tests/source.sh` additionally checks tamper detection with `sqv` and curl.

## Maintenance

The daily workflow checks stable releases and the Debian base digest. Enable Actions pull request creation in repository settings for automated proposals. Review the diff and merge manually. A push to main runs tests and a vulnerability scan. To release, run **Build and verify** on main with **publish** selected. On first publication set the GHCR package to **Public**. Anonymous verification precedes promotion to the version and `latest` tags. If a revision was already pushed, increment `REVISION` before rebuilding. To roll back, set `image` in Compose to a previously verified `ghcr.io/no9821nda/3proxy@sha256:...` digest and run `docker compose up -d`.

The release certificate fingerprint is `FC12214499FCC7BA1CFF6CDC0312384E3A73940B`. Verify any key rotation against the [upstream policy](https://github.com/3proxy/3proxy/blob/master/SECURITY.md). Upstream copyright and license notices are installed under `/usr/share/doc/3proxy/`.
