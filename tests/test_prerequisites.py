"""First-run Git checks are local, nonblocking, and keep CLI stdout intact."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from websmith import engine, prerequisites as p


class PrerequisiteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cache = patch.object(p, 'cache_root', return_value=self.root)
        self.cache.start()
        self.addCleanup(self.cache.stop)
        self.binary = self.root / 'git'
        self.binary.write_bytes(b'A Git executable')

    def check(self):
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            p.check_startup()
        return output.getvalue()

    def test_missing_git_warns_once_and_is_checked_again_after_installation(self):
        with patch.object(p.shutil, 'which', return_value=None), patch.object(p.subprocess, 'run') as run:
            self.assertIn('Installa Git', self.check())
            self.assertEqual(self.check(), '')
            run.assert_not_called()
        available = subprocess.CompletedProcess([], 0, b'git version test', b'')
        with patch.object(p.shutil, 'which', return_value=str(self.binary)), \
             patch.object(p.subprocess, 'run', return_value=available) as run:
            self.assertEqual(self.check(), '')
            self.assertEqual(self.check(), '')
            run.assert_called_once()
        state = json.loads((self.root / 'websmith/environment.json').read_bytes())
        self.assertEqual(state['status'], 'available')

    def test_unusable_launcher_is_rechecked_without_repeating_the_warning(self):
        broken = subprocess.CompletedProcess([], 72, b'', b'missing developer tools')
        available = subprocess.CompletedProcess([], 0, b'git version test', b'')
        with patch.object(p.shutil, 'which', return_value=str(self.binary)), \
             patch.object(p.subprocess, 'run', side_effect=[broken, broken, available]) as run:
            self.assertIn('Git è presente ma non riesce ad avviarsi', self.check())
            self.assertEqual(self.check(), '')
            self.assertEqual(self.check(), '')
            self.assertEqual(self.check(), '')
            self.assertEqual(run.call_count, 3)

    def test_git_removed_after_a_successful_check_is_reported(self):
        available = subprocess.CompletedProcess([], 0, b'git version test', b'')
        with patch.object(p.shutil, 'which', return_value=str(self.binary)), \
             patch.object(p.subprocess, 'run', return_value=available):
            self.assertEqual(self.check(), '')
        with patch.object(p.shutil, 'which', return_value=None):
            self.assertIn('Git non è disponibile', self.check())

    def test_probe_timeout_and_execution_errors_do_not_block_startup(self):
        for error in (subprocess.TimeoutExpired('git', 5), PermissionError('Cannot execute Git')):
            with self.subTest(error=error), patch.object(p.shutil, 'which', return_value=str(self.binary)), \
                 patch.object(p.subprocess, 'run', side_effect=error):
                # Reset only the local test marker to exercise a first launch.
                (self.root / 'websmith/environment.json').unlink(missing_ok=True)
                self.assertIn('non riesce ad avviarsi', self.check())

    def test_mac_launcher_without_developer_tools_does_not_open_installer(self):
        unavailable = subprocess.CompletedProcess([], 2, b'', b'No developer tools')
        with patch.object(p.sys, 'platform', 'darwin'), \
             patch.object(p.shutil, 'which', return_value='/usr/bin/git'), \
             patch.object(p.subprocess, 'run', return_value=unavailable) as run:
            self.assertIn('non riesce ad avviarsi', self.check())
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0], ['/usr/bin/xcode-select', '-p'])

    def test_mac_launcher_with_developer_tools_can_run_git(self):
        available = subprocess.CompletedProcess([], 0, b'', b'')
        with patch.object(p.sys, 'platform', 'darwin'), \
             patch.object(p.shutil, 'which', return_value='/usr/bin/git'), \
             patch.object(p.subprocess, 'run', return_value=available) as run:
            self.assertEqual(self.check(), '')
        self.assertEqual([call.args[0] for call in run.call_args_list],
                         [['/usr/bin/xcode-select', '-p'], ['/usr/bin/git', '--version']])

    def test_unwritable_cache_does_not_block_local_commands(self):
        with patch.object(p.shutil, 'which', return_value=None), \
             patch.object(p, 'write_plan', side_effect=PermissionError('Read-only cache')):
            self.assertIn('Installa Git', self.check())

    def test_version_stdout_stays_clean_and_help_runs_without_git(self):
        from websmith import __version__
        for arguments in (['websmith', '--version'], ['websmith', '--help']):
            with self.subTest(arguments=arguments), patch.object(p.shutil, 'which', return_value=None), \
                 patch.object(engine.sys, 'argv', arguments):
                (self.root / 'websmith/environment.json').unlink(missing_ok=True)
                stdout, stderr = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    with self.assertRaises(SystemExit) as caught:
                        engine.main()
                self.assertEqual(caught.exception.code, 0)
                self.assertIn('Installa Git', stderr.getvalue())
                if arguments[-1] == '--version':
                    self.assertEqual(stdout.getvalue().strip(), f'websmith {__version__}')
