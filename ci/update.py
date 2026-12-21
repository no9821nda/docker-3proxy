"""Refresh release and Debian pins without accepting a replaced release asset."""
import json
from pathlib import Path
import re
from urllib.request import urlopen


def fetch(url):
    with urlopen(url, timeout=30) as response:
        return json.load(response)


lock = Path('upstream.lock')
current = dict(line.split('=', 1) for line in lock.read_text().splitlines())
release = fetch('https://api.github.com/repos/3proxy/3proxy/releases/latest')
version = release['tag_name']
if not re.fullmatch(r'\d+\.\d+\.\d+(?:\.\d+)?', version) or release['prerelease'] or release['draft']:
    raise ValueError('Expected a stable release')
if tuple(map(int, version.split('.'))) < tuple(map(int, current['VERSION'].split('.'))):
    raise ValueError('Refusing downgrade')
digest = next(a['digest'] for a in release['assets'] if a['name'] == f'3proxy-{version}.tar.gz')
base = fetch('https://hub.docker.com/v2/repositories/library/debian/tags/trixie-slim')['digest']
for value in [digest, base]:
    if not re.fullmatch('sha256:[a-f0-9]{64}', value):
        raise ValueError('Unexpected digest')
sha = digest.split(':')[1]
dockerfile = Path('Dockerfile')
old = dockerfile.read_text()
new, count = re.subn(r'(?m)^ARG BASE=debian:trixie-slim@sha256:[a-f0-9]{64}$',
                     'ARG BASE=debian:trixie-slim@' + base, old)
if count != 1:
    raise ValueError('Missing base pin')
revision = 1
if current['VERSION'] == version:
    if current['SHA256'] != sha:
        raise ValueError('Source asset changed in place')
    revision = int(current['REVISION']) + int(old != new)
lock.write_text(f'VERSION={version}\nREVISION={revision}\nSHA256={sha}\n')
dockerfile.write_text(new)
