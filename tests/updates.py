"""Offline regression tests for pin changes and interrupted releases."""
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import io
import json

from ci.release import decide


class Updates(unittest.TestCase):
    def test_release(self):
        self.assertEqual(decide(None, 'old', 'old'), 'build')
        self.assertEqual(decide('new', 'old', 'old'), 'resume')
        self.assertEqual(decide('new', 'new', 'old'), 'resume')
        self.assertEqual(decide('new', 'new', 'new'), 'skip')

    def test_pins(self):
        root = Path.cwd()
        with tempfile.TemporaryDirectory() as work:
            self.addCleanup(os.chdir, root)
            os.chdir(work)
            lock = Path('upstream.lock')
            lock.write_text('VERSION=1.0.6\nREVISION=2\nSHA256=' + 'a'*64 + '\n')
            Path('Dockerfile').write_text('ARG VERIFY=debian:trixie-slim@sha256:' + 'e'*64 + '\n'
                                          'ARG BASE=alpine:3.25@sha256:' + 'b'*64 + '\n')

            def update(version, sha, base, verifier='e'):
                release = dict(tag_name=version, prerelease=False, draft=False,
                               assets=[dict(name=f'3proxy-{version}.tar.gz', digest='sha256:' + sha*64)])
                responses = [io.BytesIO(json.dumps(obj).encode()) for obj in
                             (release, dict(images=[dict(os='linux', architecture='arm64', digest='sha256:' + 'f'*64),
                                                   dict(os='linux', architecture='amd64', digest='sha256:' + base*64)]),
                              dict(digest='sha256:' + verifier*64))]
                with patch.dict(os.environ, {'GH_TOKEN': 'test-only'}), \
                        patch('urllib.request.urlopen', side_effect=responses) as requests:
                    runpy.run_path(str(root / 'ci/update.py'))
                github, alpine, debian = [call.args[0] for call in requests.call_args_list]
                self.assertEqual(github.get_header('Authorization'), 'Bearer test-only')
                self.assertIsInstance(alpine, str)
                self.assertIsInstance(debian, str)

            update('1.0.6', 'a', 'b')
            self.assertIn('REVISION=2', lock.read_text())
            update('1.0.6', 'a', 'c')
            self.assertIn('REVISION=3', lock.read_text())
            self.assertIn('alpine:3.25@sha256:' + 'c'*64, Path('Dockerfile').read_text())
            update('1.0.6', 'a', 'c', 'f')
            self.assertIn('REVISION=4', lock.read_text())
            for version in ('1.0.5', '1.0.6', '1.0.7-rc1'):
                with self.assertRaises(ValueError):
                    update(version, 'd', 'c')
            update('1.0.7', 'd', 'c')
            self.assertIn('VERSION=1.0.7\nREVISION=1', lock.read_text())
