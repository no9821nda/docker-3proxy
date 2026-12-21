"""Refresh release, Alpine and verifier pins without accepting a replaced release asset."""
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen


def fetch(url):
    with urlopen(url, timeout=30) as response:
        return json.load(response)


lock = Path('upstream.lock')
current = dict(line.split('=', 1) for line in lock.read_text().splitlines())
request = Request('https://api.github.com/repos/3proxy/3proxy/releases/latest')
if token := os.getenv('GH_TOKEN'):
    request.add_unredirected_header('Authorization', 'Bearer ' + token)
release = fetch(request)
version = release['tag_name']
if not re.fullmatch(r'\d+\.\d+\.\d+(?:\.\d+)?', version) or release['prerelease'] or release['draft']:
    raise ValueError('Expected a stable release')
if tuple(map(int, version.split('.'))) < tuple(map(int, current['VERSION'].split('.'))):
    raise ValueError('Refusing downgrade')
digest = next(a['digest'] for a in release['assets'] if a['name'] == f'3proxy-{version}.tar.gz')
hub = 'https://hub.docker.com/v2/repositories/library/'
alpine = fetch(hub + 'alpine/tags/3.25')
base, = [item['digest'] for item in alpine['images']
         if item['architecture'] == 'amd64' and item['os'] == 'linux']
verifier = fetch(hub + 'debian/tags/trixie-slim')['digest']
for value in [digest, base, verifier]:
    if not re.fullmatch('sha256:[a-f0-9]{64}', value):
        raise ValueError('Unexpected digest')
sha = digest.split(':')[1]
dockerfile = Path('Dockerfile')
old = dockerfile.read_text()
new = old
for prefix, value in [('ARG BASE=alpine:3.25@', base), ('ARG VERIFY=debian:trixie-slim@', verifier)]:
    new, count = re.subn(r'(?m)^' + re.escape(prefix) + r'sha256:[a-f0-9]{64}$', prefix + value, new)
    if count != 1:
        raise ValueError('Expected exactly one pin for ' + prefix)
revision = 1
if current['VERSION'] == version:
    if current['SHA256'] != sha:
        raise ValueError('Source asset changed in place')
    revision = int(current['REVISION']) + int(old != new)
lock.write_text(f'VERSION={version}\nREVISION={revision}\nSHA256={sha}\n')
dockerfile.write_text(new)
