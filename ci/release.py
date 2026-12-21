"""Check public GHCR tags. Fail closed on errors other than a missing tag."""
import json
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen

REPO = 'no9821nda/3proxy'


def decide(revision, version, latest):
    if revision is None:
        return 'build'
    return 'skip' if revision == version == latest else 'resume'


def digest(tag, token):
    headers = {'Authorization': 'Bearer ' + token,
               'Accept': 'application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.manifest.v1+json'}
    try:
        with urlopen(Request(f'https://ghcr.io/v2/{REPO}/manifests/{tag}', headers=headers), timeout=30) as r:
            value = r.headers.get('Docker-Content-Digest', '')
            if not re.fullmatch('sha256:[0-9a-f]{64}', value):
                raise ValueError('Missing or invalid manifest digest')
            return value
    except HTTPError as exc:
        if exc.code == 404 and json.load(exc)['errors'][0]['code'] == 'MANIFEST_UNKNOWN':
            return None
        raise


if __name__ == '__main__':
    pins = dict(line.split('=', 1) for line in Path('upstream.lock').read_text().splitlines())
    version = pins['VERSION']
    revision = version + '-r' + pins['REVISION']
    with urlopen(f'https://ghcr.io/token?service=ghcr.io&scope=repository:{REPO}:pull', timeout=30) as r:
        token = json.load(r)['token']
    values = [digest(tag, token) for tag in (revision, version, 'latest')]
    print('mode=' + decide(*values))
    print('digest=' + (values[0] or ''))
