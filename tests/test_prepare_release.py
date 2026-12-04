import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('prepare_release', Path(__file__).resolve().parents[1] / 'scripts/prepare-release.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class PrepareReleaseTests(unittest.TestCase):
    def test_verifies_all_platforms_and_builds_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for target in release.TARGETS:
                archive = root / f'websmith-{target}.zip'
                archive.write_bytes(target.encode())
                digest = hashlib.sha256(archive.read_bytes()).hexdigest()
                archive.with_suffix('.sha256').write_text(f'{digest}  {archive.name}\n')
            release.verify_assets(root)
            self.assertEqual(len(list(root.iterdir())), 10)
            self.assertEqual(len((root / 'SHA256SUMS').read_text().splitlines()), 4)
            self.assertEqual((root / 'setup.sh').read_bytes(), (release.ROOT / 'setup.sh').read_bytes())
            (root / 'websmith-linux-x64.zip').write_bytes(b'corrupt')
            with self.assertRaisesRegex(ValueError, 'Checksum non valido'):
                release.verify_assets(root)

    def test_skipping_windows_prepares_exactly_three_platforms(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            targets = release.TARGETS[:3]
            for target in targets:
                archive = root / f'websmith-{target}.zip'
                archive.write_bytes(target.encode())
                digest = hashlib.sha256(archive.read_bytes()).hexdigest()
                archive.with_suffix('.sha256').write_text(f'{digest}  {archive.name}\n')
            release.verify_assets(root, targets)
            self.assertEqual(len(list(root.iterdir())), 8)
            self.assertEqual(len((root / 'SHA256SUMS').read_text().splitlines()), 3)
            self.assertNotIn('win32', (root / 'SHA256SUMS').read_text())

    def test_retries_transient_github_error(self):
        from subprocess import CompletedProcess
        with patch.object(release.subprocess, 'run', side_effect=[
            CompletedProcess(['gh'], 1, '', 'HTTP 504: timeout'),
            CompletedProcess(['gh'], 0, 'ok', ''),
        ]) as run, patch.object(release.time, 'sleep'):
            self.assertEqual(release.command('gh', retry=True), 'ok')
            self.assertEqual(run.call_count, 2)

    def test_does_not_prepare_after_failed_workflow(self):
        import json
        failed = json.dumps([dict(databaseId=1, headSha='abc', status='completed', conclusion='failure')])
        with patch.object(release, 'command', return_value=failed):
            with self.assertRaisesRegex(RuntimeError, 'Workflow non riuscito'):
                release.verified_runs('abc')


if __name__ == '__main__':
    unittest.main()
