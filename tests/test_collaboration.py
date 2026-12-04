import contextlib
import errno
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import yaml

from websmith import collaboration as c


@unittest.skipUnless(shutil.which('git'), 'Git is required for collaboration')
class CollaborationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='websmith team ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.remote = self.root / 'websmith-sites.git'
        self.catalog = self.remote
        c.init_repo(self.remote)
        self.giovanni = self.root / 'Giovanni'
        self.marta = self.root / 'Marta'
        self.giovanni.mkdir()
        self.config_g = self.root / 'giovanni.json'
        self.config_m = self.root / 'marta.json'
        self.ok_cli(self.giovanni, 'init', '--yes', '--id', 'miosito', '--name', 'Il mio sito',
                    '--url', 'https://miosito.it', '--agent', 'codex', '--offline')
        self.page = 'contents/it/pages/home.md'
        source = self.giovanni / self.page
        source.write_text(source.read_text(encoding='utf-8').split('## Pagina di esempio')[0] +
                          '## Un sito condiviso\n\n' + '\n'.join(f'Riga {i}.' for i in range(30)) + '\n', encoding='utf-8')
        (self.giovanni / 'local-skills/TONE_OF_VOICE.local.md').write_text('Voce comune del gruppo.\n', encoding='utf-8')
        (self.giovanni / 'media/shared.bin').write_bytes(b'original\x00image')
        for config, name in [(self.config_g, 'Giovanni'), (self.config_m, 'Marta')]:
            self.ok('configure', config=config, catalog=str(self.catalog), name=name, email=name.lower() + '@example.test')
        self.ok('put', self.giovanni)
        self.marta.mkdir()
        self.ok('get', self.marta, config=self.config_m, site_id='miosito.it')

    def invoke(self, action, root=None, **options):
        values = dict(collaboration_action=action, site_root=root, config=self.config_g,
                      branch='main', name=None, email=None, remote=None, catalog=None,
                      site_id=None, agent='codex', offline=True,
                      dry_run=False, message=None)
        values.update(options)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = c.command_collaboration(SimpleNamespace(**values))
        return result, output.getvalue()

    def ok(self, *args, **kwargs):
        result, output = self.invoke(*args, **kwargs)
        self.assertEqual(result, 0, output)
        return output

    def ok_cli(self, root, *args):
        command = ([os.environ['WEBSMITH_TEST_BINARY']] if os.environ.get('WEBSMITH_TEST_BINARY')
                   else [sys.executable, '-m', 'websmith'])
        result = subprocess.run([*command, *map(str, args)], cwd=root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def head(self, remote=None):
        return c.git('rev-parse', 'refs/heads/main', repo=remote or self.remote).stdout

    def working_files(self, root):
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*')
                if p.is_file() and '.websmith' not in p.relative_to(root).parts and '.git' not in p.relative_to(root).parts}

    def edit(self, root, old, new):
        path = root / self.page
        path.write_text(path.read_text(encoding='utf-8').replace(old, new), encoding='utf-8')

    def conflict(self):
        self.edit(self.giovanni, 'Riga 5.', 'Testo di Giovanni.')
        self.edit(self.marta, 'Riga 5.', 'Testo di Marta.')
        self.ok('put', self.giovanni)

    def new_site(self, name='new local site'):
        root = self.root / name
        root.mkdir()
        self.ok_cli(root, 'init', '--yes', '--id', 'nuovo', '--name', 'Nuovo sito',
                    '--url', 'https://nuovo.test', '--agent', 'none', '--offline')
        return root

    def remove_registration(self, site_id):
        commit = self.head().decode().strip()
        old = {'sites.json': c.blob(self.remote, commit, 'sites.json')}
        value = json.loads(old['sites.json'])
        value['sites'] = [site for site in value['sites'] if site['id'] != site_id]
        value['team_note'] = 'Conservare i metadati del gruppo'
        new = {'sites.json': c.encoded(value)}
        prepared = c.commit_snapshot(self.remote, commit, old, new, 'Admin', 'admin@example.test',
                                     'Simula un sito inviato prima della registrazione automatica')
        c.git('update-ref', 'refs/heads/main', prepared, repo=self.remote)

    def test_first_put_uses_team_profile_and_registers_site_in_the_same_commit(self):
        root = self.new_site()
        profile = self.root / 'team-put.json'
        profile.write_bytes(c.encoded(dict(version=1, catalog=str(self.remote), branch='main')))
        personal = self.root / 'new-author.json'
        parent = self.head().decode().strip()
        self.ok_cli(root, 'collaboration', '--config', personal, '--team-config', profile,
                    'put', '--name', 'Nuova autrice', '--email', 'autrice@example.test',
                    '--message', 'Primo invio')
        state = c.state_for(root)
        self.assertEqual(state['site_id'], 'nuovo')
        self.assertEqual(state['identity'], dict(name='Nuova autrice', email='autrice@example.test'))
        self.assertEqual(json.loads(personal.read_bytes())['identity'], state['identity'])
        self.assertTrue(c.has_blob(self.remote, state['base'], 'sites/nuovo/' + c.MANIFEST))
        self.assertIn('nuovo', [s['id'] for s in c.catalog_entries(self.remote, state['base'])])
        self.assertEqual(c.git('rev-parse', state['base'] + '^', repo=self.remote).stdout.decode().strip(), parent)
        self.assertIn('nuovo', self.ok('list', config=personal))
        destination = self.root / 'automatic download'
        destination.mkdir()
        self.ok('get', destination, config=self.config_m, site_id='nuovo')
        self.assertEqual((root / self.page).read_bytes(), (destination / self.page).read_bytes())

    def test_put_registers_legacy_site_without_content_changes_and_preserves_catalog(self):
        self.remove_registration('miosito')
        previous = self.head().decode().strip()
        tree = c.git('rev-parse', previous + ':sites', repo=self.remote).stdout
        before = self.working_files(self.giovanni)
        with patch.object(c, 'push', wraps=c.push) as push:
            output = self.ok('put', self.giovanni)
        push.assert_called_once()
        self.assertIn('Sito aggiunto al catalogo', output)
        commit = self.head().decode().strip()
        self.assertEqual(c.git('rev-parse', commit + ':sites', repo=self.remote).stdout, tree)
        value = json.loads(c.blob(self.remote, commit, 'sites.json'))
        self.assertEqual(value['team_note'], 'Conservare i metadati del gruppo')
        self.assertEqual([site['id'] for site in value['sites']], ['miosito'])
        self.assertEqual(before, self.working_files(self.giovanni))
        self.assertEqual(c.state_for(self.giovanni)['base'], commit)
        self.ok('put', self.giovanni)
        self.assertEqual(commit, self.head().decode().strip())

    def test_put_registration_preview_changes_no_remote_or_local_state(self):
        self.remove_registration('miosito')
        head, before = self.head(), self.working_files(self.giovanni)
        state = (self.giovanni / c.STATE).read_bytes()
        with patch.object(c, 'push') as push:
            output = self.ok('put', self.giovanni, dry_run=True)
        push.assert_not_called()
        self.assertIn('Aggiungerei il sito al catalogo', output)
        self.assertEqual(head, self.head())
        self.assertEqual(before, self.working_files(self.giovanni))
        self.assertEqual(state, (self.giovanni / c.STATE).read_bytes())

    def test_put_rejects_mismatched_catalog_entry_without_sending_content(self):
        manifest = self.giovanni / c.MANIFEST
        data = yaml.safe_load(manifest.read_bytes())
        data['site']['base_url'] = 'https://different.test'
        manifest.write_text(yaml.safe_dump(data), encoding='utf-8')
        self.edit(self.giovanni, 'Riga 2.', 'Una modifica da conservare.')
        before, head = self.working_files(self.giovanni), self.head()
        state = (self.giovanni / c.STATE).read_bytes()
        with patch.object(c, 'push') as push:
            result, output = self.invoke('put', self.giovanni)
        self.assertEqual(result, 2, output)
        self.assertIn('configurazione diversa', output)
        push.assert_not_called()
        self.assertEqual(head, self.head())
        self.assertEqual(before, self.working_files(self.giovanni))
        self.assertEqual(state, (self.giovanni / c.STATE).read_bytes())

    def test_register_prepares_access_in_its_temporary_repository(self):
        root = self.new_site()
        self.ok('put', root)
        self.remove_registration('nuovo')
        before = (root / c.STATE).read_bytes()
        fetch = c.fetch

        with patch('websmith.onboarding.ensure_access') as access:
            def authenticated_fetch(repo, remote, branch, **options):
                access.assert_called_once()
                self.assertEqual(access.call_args.args[1], repo)
                self.assertEqual(access.call_args.args[2]['catalog'], str(self.remote))
                self.assertNotEqual(repo, c.repository_path(root))
                return fetch(repo, remote, branch, **options)

            with patch.object(c, 'fetch', side_effect=authenticated_fetch):
                self.ok('register', root)

        self.assertIn('nuovo', self.ok('list', config=self.config_m))
        self.assertEqual(before, (root / c.STATE).read_bytes())
        destination = self.root / 'registered download'
        destination.mkdir()
        self.ok('get', destination, config=self.config_m, site_id='nuovo')
        self.assertEqual((root / self.page).read_bytes(), (destination / self.page).read_bytes())

    def test_register_failed_access_preserves_catalog_and_site(self):
        root = self.new_site()
        self.ok('put', root)
        self.remove_registration('nuovo')
        before, head = self.working_files(root), self.head()
        state = (root / c.STATE).read_bytes()
        with patch('websmith.onboarding.ensure_access', side_effect=c.CollaborationError('Accesso interrotto')):
            result, output = self.invoke('register', root)
        self.assertEqual(result, 2, output)
        self.assertIn('Accesso interrotto', output)
        self.assertEqual(head, self.head())
        self.assertEqual(before, self.working_files(root))
        self.assertEqual(state, (root / c.STATE).read_bytes())

    def test_first_put_preview_needs_no_author_and_saves_no_connection(self):
        root = self.new_site()
        profile = self.root / 'team-preview.json'
        profile.write_bytes(c.encoded(dict(version=1, catalog=str(self.remote), branch='main')))
        personal = self.root / 'preview-author.json'
        before, head = self.working_files(root), self.head()
        with patch('websmith.onboarding.author_identity') as author:
            output = self.ok('put', root, config=personal, team_config=profile, dry_run=True)
        author.assert_not_called()
        self.assertIn('Anteprima', output)
        self.assertIn('Aggiungerei il sito al catalogo', output)
        self.assertEqual(before, self.working_files(root))
        self.assertEqual(head, self.head())
        self.assertFalse(personal.exists())
        self.assertFalse((root / c.STATE).exists())
        self.assertFalse((root / c.REPO).exists())
        self.ok('put', root)

    def test_first_put_failed_access_preserves_sources_and_configuration(self):
        root = self.new_site()
        before = self.working_files(root)
        config, head = self.config_g.read_bytes(), self.head()
        with patch('websmith.onboarding.ensure_access', side_effect=c.CollaborationError('Accesso interrotto')):
            result, output = self.invoke('put', root)
        self.assertEqual(result, 2, output)
        self.assertEqual(before, self.working_files(root))
        self.assertEqual(config, self.config_g.read_bytes())
        self.assertEqual(head, self.head())
        self.assertFalse((root / c.STATE).exists())
        self.assertFalse((root / c.REPO).exists())

    def test_first_put_shares_drafts_and_generated_output(self):
        root = self.new_site()
        draft = root / 'contents/it/stories/bozza.md'
        draft.parent.mkdir(parents=True)
        draft.write_bytes(b'# Bozza senza frontmatter')
        (root / 'web/index.html').write_bytes(b'<html>Output esistente</html>')
        self.ok('put', root)
        commit = c.state_for(root)['base']
        self.assertEqual(c.blob(self.remote, commit, 'sites/nuovo/contents/it/stories/bozza.md'), draft.read_bytes())
        self.assertEqual(c.blob(self.remote, commit, 'sites/nuovo/web/index.html'), b'<html>Output esistente</html>')

    def test_first_put_rejects_bad_configuration_before_preparing_access(self):
        root = self.new_site()
        manifest = root / c.MANIFEST
        data = yaml.safe_load(manifest.read_bytes())
        del data['site']['name']
        manifest.write_text(yaml.safe_dump(data), encoding='utf-8')
        before, head = self.working_files(root), self.head()
        with patch('websmith.onboarding.ensure_access') as access:
            result, output = self.invoke('put', root)
        access.assert_not_called()
        self.assertEqual(result, 2, output)
        self.assertEqual(before, self.working_files(root))
        self.assertEqual(head, self.head())
        self.assertFalse((root / c.STATE).exists())

    def test_first_put_conflicts_can_be_resolved_without_sending_or_changing_sources(self):
        root = self.root / 'unlinked copy'
        shutil.copytree(self.marta, root, ignore=lambda folder, names:
                        ['collaboration'] if Path(folder) == self.marta / '.websmith' else [])
        self.edit(root, 'Riga 3.', 'Una nuova versione locale.')
        before, head = self.working_files(root), self.head()
        result, output = self.invoke('put', root)
        self.assertEqual(result, 1, output)
        self.assertEqual(before, self.working_files(root))
        self.assertEqual(head, self.head())
        self.assertIsNone(c.state_for(root)['base'])
        self.ok('resolve', root, path=self.page, use='local')
        self.ok('put', root)
        content = c.blob(self.remote, c.state_for(root)['base'], 'sites/miosito/' + self.page)
        self.assertIn(b'Una nuova versione locale.', content)

    def test_first_put_failed_upload_keeps_connection_for_retry(self):
        root = self.new_site()
        before, head = self.working_files(root), self.head()
        with patch.object(c, 'push', side_effect=c.CollaborationError('Invio interrotto')):
            result, output = self.invoke('put', root)
        self.assertEqual(result, 2, output)
        self.assertEqual(before, self.working_files(root))
        self.assertEqual(head, self.head())
        self.assertIsNone(c.state_for(root)['base'])
        self.assertNotIn('nuovo', self.ok('list'))
        self.assertFalse(c.has_blob(self.remote, self.head().decode().strip(), 'sites/nuovo/' + c.MANIFEST))
        self.ok('put', root)
        self.assertTrue(c.has_blob(self.remote, c.state_for(root)['base'], 'sites/nuovo/' + c.MANIFEST))
        self.assertIn('nuovo', self.ok('list'))

    def test_connected_put_uses_saved_repository_and_author(self):
        before = (self.marta / c.STATE).read_bytes()
        with patch.object(c, 'settings', side_effect=AssertionError('Use the saved connection')), \
             patch('websmith.onboarding.author_identity', side_effect=AssertionError('Use the saved author')), \
             patch('websmith.onboarding.ensure_access') as access:
            self.ok('put', self.marta, name='Ignored', email='ignored@example.test', no_login=True)
        access.assert_called_once()
        self.assertEqual(access.call_args.args[2]['catalog'], str(self.remote))
        self.assertEqual(before, (self.marta / c.STATE).read_bytes())

    def test_catalog_get_cli_and_noop_sharing(self):
        output = self.ok_cli(self.root, 'collaboration', '--config', self.config_m, 'list')
        self.assertIn('miosito', output)
        self.assertIn('miosito.it', output)
        self.assertEqual((self.marta / 'local-skills/TONE_OF_VOICE.local.md').read_text(encoding='utf-8'), 'Voce comune del gruppo.\n')
        self.assertTrue((self.marta / '.agents/skills/collaboration/SKILL.md').is_file())
        before = self.head()
        self.ok('put', self.marta)
        self.assertEqual(before, self.head())
        self.assertIn('allineata', self.ok('status', self.marta))
        before = self.working_files(self.marta)
        self.ok('get', self.marta, config=self.config_m)
        self.assertEqual(before, self.working_files(self.marta))

    def test_first_get_configures_a_new_colleague_from_the_team_profile(self):
        profile = self.root / 'team.json'
        profile.write_bytes(c.encoded(dict(version=1, catalog=str(self.catalog), branch='main')))
        personal = self.root / 'new-colleague.json'
        destination = self.root / 'new colleague site'
        self.ok_cli(self.root, 'collaboration', '--config', personal, '--team-config', profile,
                    'list')
        self.assertFalse(personal.exists())  # Listing sites does not require an author's identity.
        destination.mkdir()
        self.ok_cli(destination, 'collaboration', '--config', personal, '--team-config', profile,
                    'get', 'miosito.it', '--offline',
                    '--name', 'Nuova collega', '--email', 'collega@example.test')
        self.assertEqual((destination / self.page).read_bytes(), (self.giovanni / self.page).read_bytes())
        config = json.loads(personal.read_text())
        self.assertEqual(config['catalog'], str(self.catalog))
        self.assertEqual(config['identity'], dict(name='Nuova collega', email='collega@example.test'))
        self.assertEqual(c.state_for(destination)['identity'], config['identity'])
        before = personal.read_bytes()
        profile.unlink()
        another = self.root / 'another copy'
        another.mkdir()
        self.ok_cli(another, 'collaboration', '--config', personal, 'get', 'miosito.it', '--offline')
        self.assertEqual(personal.read_bytes(), before)

    def test_get_uses_current_directory_for_first_download_and_updates(self):
        root = self.root / 'current directory'
        root.mkdir()
        (root / 'notes.txt').write_bytes(b'Local notes')
        output = self.ok_cli(root, 'collaboration', '--config', self.config_m,
                             'get', 'miosito', '--offline')
        self.assertIn('Aggiornamenti ricevuti', output)
        self.assertEqual(c.state_for(root)['site_id'], 'miosito')
        self.assertFalse((root / 'miosito').exists())
        self.assertEqual((root / 'notes.txt').read_bytes(), b'Local notes')
        self.edit(self.giovanni, 'Riga 3.', 'Aggiornamento ricevuto con get.')
        self.ok('put', self.giovanni)
        self.ok_cli(root, 'collaboration', '--config', self.config_m, 'get')
        self.assertIn('Aggiornamento ricevuto con get.', (root / self.page).read_text())
        self.ok_cli(root, 'collaboration', '--config', self.config_m, 'get', 'miosito.it')

    def test_first_get_catalog_choice_and_noninteractive_listing(self):
        root = self.root / 'choose site'
        root.mkdir()
        with patch.object(c.sys.stdin, 'isatty', return_value=False):
            result, output = self.invoke('get', root)
        self.assertEqual(result, 2, output)
        self.assertIn('miosito', output)
        self.assertIn('get IDENTIFICATIVO', output)
        self.assertFalse((root / c.STATE).exists())
        with patch.object(c.sys.stdin, 'isatty', return_value=True), patch('builtins.input', return_value='1') as question:
            self.ok('get', root)
        question.assert_called_once()
        self.assertEqual(c.state_for(root)['site_id'], 'miosito')
        self.assertFalse((root / 'miosito').exists())

    def test_first_get_preserves_overlapping_files_until_resolution(self):
        root = self.root / 'overlapping site'
        root.mkdir()
        path = root / self.page
        path.parent.mkdir(parents=True)
        path.write_bytes(b'Local unfinished draft without frontmatter')
        (root / 'notes.txt').write_bytes(b'Keep notes')
        before = self.working_files(root)
        result, output = self.invoke('get', root, site_id='miosito')
        self.assertEqual(result, 1, output)
        self.assertIn(self.page, output)
        self.assertEqual(before, self.working_files(root))
        self.assertFalse((root / c.MANIFEST).exists())
        self.assertIsNone(c.state_for(root)['base'])
        with patch.object(c.Path, 'cwd', return_value=root):
            self.ok('resolve', path=self.page, use='local')
            self.ok('get')
        self.assertEqual(path.read_bytes(), before[self.page])
        self.assertTrue((root / c.MANIFEST).is_file())
        self.assertTrue((root / '.agents/skills/collaboration/SKILL.md').is_file())
        self.assertEqual((root / 'notes.txt').read_bytes(), b'Keep notes')
        self.assertNotIn('initializing', c.state_for(root))

    def test_first_get_shared_resolution_backs_up_original(self):
        root = self.root / 'shared choice'
        root.mkdir()
        path = root / self.page
        path.parent.mkdir(parents=True)
        path.write_bytes(b'Local version')
        result, _ = self.invoke('get', root, site_id='miosito')
        self.assertEqual(result, 1)
        self.ok('resolve', root, path=self.page, use='shared')
        self.ok('get', root)
        self.assertEqual(path.read_bytes(), (self.giovanni / self.page).read_bytes())
        backups = list((root / '.websmith/collaboration/backups').glob('*/files/' + self.page))
        self.assertTrue(any(p.read_bytes() == b'Local version' for p in backups))

    def test_first_get_dry_run_changes_no_sources_settings_or_connection(self):
        for conflict in (False, True):
            with self.subTest(conflict=conflict):
                root = self.root / ('preview' + str(conflict))
                root.mkdir()
                if conflict:
                    path = root / self.page
                    path.parent.mkdir(parents=True)
                    path.write_bytes(b'Local draft')
                before = self.working_files(root)
                config = self.config_m.read_bytes()
                head = self.head()
                result, output = self.invoke('get', root, site_id='miosito', config=self.config_m, dry_run=True)
                self.assertEqual(result, 1 if conflict else 0, output)
                self.assertIn(self.page, output)
                self.assertEqual(before, self.working_files(root))
                self.assertEqual(config, self.config_m.read_bytes())
                self.assertEqual(head, self.head())
                self.assertFalse((root / c.STATE).exists())
                self.assertFalse((root / c.REPO).exists())
                self.assertFalse((root / '.websmith/project.json').exists())
                self.assertFalse((root / '.websmith/collaboration/conflicts').exists())
                if not conflict:
                    self.ok('get', root, site_id='miosito')

    def test_first_get_does_not_infer_a_parent_site(self):
        root = self.marta / 'independent'
        root.mkdir()
        parent_state = (self.marta / c.STATE).read_bytes()
        with patch.object(c.Path, 'cwd', return_value=root):
            self.ok('get', site_id='miosito')
        self.assertEqual((self.marta / c.STATE).read_bytes(), parent_state)
        self.assertEqual(c.state_for(root)['site_id'], 'miosito')

    def test_first_get_rejects_an_existing_different_site(self):
        root = self.root / 'different local site'
        root.mkdir()
        self.ok_cli(root, 'init', '--yes', '--id', 'altro', '--offline', '--agent', 'none')
        before = self.working_files(root)
        result, output = self.invoke('get', root, site_id='miosito')
        self.assertEqual(result, 2, output)
        self.assertIn('altro sito', output)
        self.assertEqual(before, self.working_files(root))
        self.assertFalse((root / c.STATE).exists())

    def test_first_get_preserves_existing_machine_files_and_installation_inventory(self):
        root = self.root / 'existing instructions'
        root.mkdir()
        name = '.websmith/AGENTS.md'
        path = root / name
        path.parent.mkdir()
        path.write_bytes(b'Existing machine instructions')
        self.ok('get', root, site_id='miosito')
        self.assertEqual(path.read_bytes(), b'Existing machine instructions')
        inventory = json.loads((root / '.websmith/installed-files.json').read_bytes())
        self.assertNotIn(name, inventory)
        self.ok_cli(root, 'update', '--dry-run', '--offline')
        self.assertEqual(path.read_bytes(), b'Existing machine instructions')


    def test_failed_instruction_preparation_preserves_sources_and_can_retry(self):
        root = self.root / 'failed preparation'
        root.mkdir()
        (root / 'notes.txt').write_bytes(b'Keep notes')
        before = self.working_files(root)
        with patch('websmith.initialize.command_init', return_value=2):
            result, output = self.invoke('get', root, site_id='miosito')
        self.assertEqual(result, 2, output)
        self.assertEqual(before, self.working_files(root))
        self.assertFalse((root / c.STATE).exists())
        self.assertFalse((root / c.REPO).exists())
        self.ok('get', root, site_id='miosito')

    @unittest.skipIf(os.name == 'nt', 'POSIX symlinks')
    def test_first_get_rejects_symlinks_and_file_directory_obstructions(self):
        outside = self.root / 'outside'
        outside.mkdir()
        for kind in ('symlink', 'file', 'directory'):
            with self.subTest(kind=kind):
                root = self.root / kind
                root.mkdir()
                if kind == 'symlink':
                    (root / 'contents').symlink_to(outside, target_is_directory=True)
                elif kind == 'file':
                    (root / 'contents').write_bytes(b'Keep local file')
                else:
                    (root / self.page).mkdir(parents=True)
                before = self.working_files(root)
                result, output = self.invoke('get', root, site_id='miosito')
                self.assertEqual(result, 2, output)
                self.assertEqual(before, self.working_files(root))
                self.assertEqual(list(outside.iterdir()), [])
                self.assertFalse((root / c.STATE).exists())

    def test_legacy_layout_migration_is_shared_and_received(self):
        from test_layout import legacy_layout
        legacy_layout(self.giovanni)
        self.ok('put', self.giovanni)
        self.ok('get', self.marta)
        self.assertTrue((self.marta / 'websmith.yaml').is_file())
        self.assertFalse((self.marta / '.websmith/websmith.yaml').exists())
        self.ok_cli(self.giovanni, 'update', '--offline')
        self.ok('put', self.giovanni)
        self.ok('get', self.marta)
        self.assertFalse((self.marta / 'websmith.yaml').exists())
        self.assertTrue((self.marta / '.websmith/websmith.yaml').is_file())
        self.assertEqual((self.marta / 'local-skills/TONE_OF_VOICE.local.md').read_text(), 'Voce comune del gruppo.\n')
        self.ok_cli(self.marta, 'validate-site')

    def test_hidden_runtime_state_is_never_shared(self):
        selected = c.selection([(self.giovanni / '.websmith/websmith.yaml').read_bytes()])
        for path in ('.websmith/inbox.json', '.websmith/project.json', '.websmith/installed-files.json',
                     '.websmith/collaboration/state.json', '.websmith/scripts/.env',
                     '.websmith/scripts/.git/config', '.WEBSMITH/inbox.json'):
            self.assertFalse(selected.includes(path), path)
        self.assertTrue(selected.includes('.websmith/websmith.yaml'))
        self.assertTrue(selected.includes('local-skills/TONE_OF_VOICE.local.md'))

    def test_two_authors_automatic_text_merge_and_dry_run(self):
        self.edit(self.giovanni, 'Riga 2.', 'Giovanni aggiorna l’apertura.')
        self.edit(self.marta, 'Riga 25.', 'Marta aggiorna la chiusura.')
        self.ok('put', self.giovanni)
        before = self.working_files(self.marta)
        old_state = (self.marta / c.STATE).read_bytes()
        remote = self.head()
        self.ok('get', self.marta, dry_run=True)
        self.assertEqual(before, self.working_files(self.marta))
        self.assertEqual(old_state, (self.marta / c.STATE).read_bytes())
        self.ok('get', self.marta)
        text = (self.marta / self.page).read_text(encoding='utf-8')
        self.assertIn('Giovanni aggiorna l’apertura.', text)
        self.assertIn('Marta aggiorna la chiusura.', text)
        self.assertEqual(remote, self.head())  # Receiving never sends local edits.
        self.ok('put', self.marta, message='Testo aggiornato insieme')
        self.ok('get', self.giovanni)
        self.assertEqual((self.giovanni / self.page).read_bytes(), (self.marta / self.page).read_bytes())

    def test_conflict_preserves_all_sources_and_requires_explicit_choice(self):
        self.conflict()
        before = self.working_files(self.marta)
        state = (self.marta / c.STATE).read_bytes()
        remote = self.head()
        result, output = self.invoke('put', self.marta)
        self.assertEqual(result, 1, output)
        self.assertIn(self.page, output)
        self.assertEqual(before, self.working_files(self.marta))
        self.assertEqual(state, (self.marta / c.STATE).read_bytes())
        self.assertEqual(remote, self.head())
        versions = list((self.marta / '.websmith/collaboration/conflicts').glob('*/versions.json'))
        self.assertEqual(len(versions), 1)
        self.assertIn(b'Testo di Marta.', (versions[0].parent / 'local').read_bytes())
        self.assertIn(b'Testo di Giovanni.', (versions[0].parent / 'shared').read_bytes())
        self.ok('resolve', self.marta, path=self.page, use='shared')
        self.ok('get', self.marta)
        self.assertEqual((self.giovanni / self.page).read_bytes(), (self.marta / self.page).read_bytes())
        backups = list((self.marta / '.websmith/collaboration/backups').glob('*/files/' + self.page))
        self.assertTrue(any(b'Testo di Marta.' in path.read_bytes() for path in backups))

    def test_resolution_is_invalidated_if_either_version_changes(self):
        self.conflict()
        self.ok('resolve', self.marta, path=self.page, use='local')
        self.edit(self.giovanni, 'Testo di Giovanni.', 'Nuovo testo di Giovanni.')
        self.ok('put', self.giovanni)
        before = self.working_files(self.marta)
        result, _ = self.invoke('get', self.marta)
        self.assertEqual(result, 1)
        self.assertEqual(before, self.working_files(self.marta))

    def test_binary_conflicts_and_deletion_are_handled_without_markers(self):
        (self.giovanni / 'media/shared.bin').unlink()
        (self.marta / 'media/shared.bin').write_bytes(b'Marta\x00binary')
        self.ok('put', self.giovanni)
        result, _ = self.invoke('get', self.marta)
        self.assertEqual(result, 1)
        self.assertEqual((self.marta / 'media/shared.bin').read_bytes(), b'Marta\x00binary')
        self.ok('resolve', self.marta, path='media/shared.bin', use='shared')
        self.ok('get', self.marta)
        self.assertFalse((self.marta / 'media/shared.bin').exists())

    def test_generated_output_is_shared_but_machine_state_and_secrets_are_not(self):
        (self.giovanni / 'media/.env.local').write_text('NOT-A-REAL-SECRET', encoding='utf-8')
        (self.giovanni / 'media/private.key').write_text('NOT-A-REAL-KEY', encoding='utf-8')
        (self.giovanni / '.websmith/private.json').write_text('personal data', encoding='utf-8')
        (self.giovanni / 'web').mkdir(exist_ok=True)
        output = {
            'web/index.html': b'<html>Published site</html>',
            'web/css/site.css': b'body { color: purple; }',
            'web/images/hero.webp': b'generated\x00image',
        }
        for name, content in output.items():
            path = self.giovanni / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        (self.giovanni / 'web/.env.local').write_text('NOT-A-REAL-SECRET', encoding='utf-8')
        (self.giovanni / 'web/private.key').write_text('NOT-A-REAL-KEY', encoding='utf-8')
        (self.giovanni / 'media/new.webp').write_bytes(b'new image')
        self.ok('put', self.giovanni)
        tracked = c.git('ls-tree', '-r', '--name-only', 'refs/heads/main', repo=self.remote).stdout.decode()
        self.assertIn('media/new.webp', tracked)
        self.assertNotIn('.env', tracked)
        self.assertNotIn('.key', tracked)
        for name in ('.websmith/inbox.json', '.websmith/project.json', '.websmith/installed-files.json',
                     '.websmith/collaboration/', '.websmith/update-backups/'):
            self.assertNotIn(name, tracked)
        for name in output:
            self.assertIn('sites/miosito/' + name, tracked)
        self.ok('get', self.marta)
        self.assertEqual((self.marta / 'media/new.webp').read_bytes(), b'new image')
        self.assertFalse((self.marta / 'media/.env.local').exists())
        self.assertFalse((self.marta / 'web/.env.local').exists())
        self.assertFalse((self.marta / 'web/private.key').exists())
        destination = self.root / 'site with output'
        destination.mkdir()
        self.ok('get', destination, config=self.config_m, site_id='miosito')
        for root in (self.marta, destination):
            for name, content in output.items():
                self.assertEqual((root / name).read_bytes(), content)
            self.assertFalse((root / 'web/.env.local').exists())
            self.assertFalse((root / 'web/private.key').exists())
        (self.giovanni / 'web/index.html').write_bytes(b'<html>Updated site</html>')
        (self.giovanni / 'web/images/hero.webp').write_bytes(b'updated\x00image')
        (self.giovanni / 'web/css/site.css').unlink()
        self.ok('put', self.giovanni)
        self.ok('get', self.marta)
        self.assertEqual((self.marta / 'web/index.html').read_bytes(), b'<html>Updated site</html>')
        self.assertEqual((self.marta / 'web/images/hero.webp').read_bytes(), b'updated\x00image')
        self.assertFalse((self.marta / 'web/css/site.css').exists())

    def test_output_directory_is_selected_from_the_manifest(self):
        manifest = self.giovanni / c.MANIFEST
        data = yaml.safe_load(manifest.read_bytes())
        data['paths']['output'] = 'public'
        data['content']['languages']['it']['output'] = 'public/it'
        data['styles']['publish']['templates/CSS/main.css'] = 'public/shared/css/main.css'
        data['assets']['shared_images']['output'] = 'public/shared/images'
        data['brand']['published_logo'] = 'public/shared/images/logo.svg'
        data['root_redirect']['output'] = 'public/index.html'
        manifest.write_text(yaml.safe_dump(data), encoding='utf-8')
        (self.giovanni / 'public').mkdir()
        (self.giovanni / 'public/index.html').write_bytes(b'<html>Custom output</html>')
        (self.giovanni / 'public/.env').write_bytes(b'NOT-A-REAL-SECRET')
        self.ok('put', self.giovanni)
        tracked = c.git('ls-tree', '-r', '--name-only', 'refs/heads/main', repo=self.remote).stdout.decode()
        self.assertIn('sites/miosito/public/index.html', tracked)
        self.assertNotIn('public/.env', tracked)
        self.ok('get', self.marta)
        self.assertEqual((self.marta / 'public/index.html').read_bytes(), b'<html>Custom output</html>')
        self.assertFalse((self.marta / 'public/.env').exists())

    def test_unfinished_content_can_be_previewed_shared_received_and_downloaded(self):
        from websmith.engine import command_validate_frontmatter, command_validate_pages

        source = self.marta / self.page
        source.write_text(source.read_text(encoding='utf-8').replace('slug: home\n', '') +
                          '\n<!-- component: unfinished -->\nWork in progress.\n<!-- /component -->\n', encoding='utf-8')
        draft = 'contents/it/stories/intervista-giovanni-puliti.md'
        (self.marta / draft).parent.mkdir(parents=True, exist_ok=True)
        (self.marta / draft).write_text('# Intervista in lavorazione\n\nAppunti senza frontmatter.\n', encoding='utf-8')
        expected = {name: (self.marta / name).read_bytes() for name in (self.page, draft)}
        before = self.head()
        state = (self.marta / c.STATE).read_bytes()
        output = self.ok('put', self.marta, dry_run=True)
        self.assertIn(draft, output)
        self.assertEqual(before, self.head())
        self.assertEqual(state, (self.marta / c.STATE).read_bytes())
        self.ok('put', self.marta)
        for name, content in expected.items():
            self.assertEqual(c.git('show', 'refs/heads/main:sites/miosito/' + name,
                                   repo=self.remote).stdout, content)
        before = self.working_files(self.giovanni)
        self.ok('get', self.giovanni, dry_run=True)
        self.assertEqual(before, self.working_files(self.giovanni))
        self.ok('get', self.giovanni)
        destination = self.root / 'unfinished site'
        destination.mkdir()
        self.ok('get', destination, config=self.config_m, site_id='miosito')
        for root in (self.marta, self.giovanni, destination):
            for name, content in expected.items():
                self.assertEqual((root / name).read_bytes(), content)
        # Collaboration does not disable explicit content validation.
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertNotEqual(command_validate_frontmatter(SimpleNamespace(site=str(destination))), 0)
            self.assertNotEqual(command_validate_pages(SimpleNamespace(site=str(destination), lang='all')), 0)

    def test_validation_blocks_invalid_manifest_before_upload(self):
        before = self.head()
        source = self.marta / c.MANIFEST
        data = yaml.safe_load(source.read_bytes())
        del data['site']['name']
        source.write_text(yaml.safe_dump(data), encoding='utf-8')
        content = source.read_bytes()
        state = (self.marta / c.STATE).read_bytes()
        result, output = self.invoke('put', self.marta)
        self.assertEqual(result, 2, output)
        self.assertIn('correzioni', output)
        self.assertEqual(before, self.head())
        self.assertEqual(content, source.read_bytes())
        self.assertEqual(state, (self.marta / c.STATE).read_bytes())

    def test_existing_user_git_index_and_branch_are_untouched(self):
        subprocess.run(['git', 'init', str(self.giovanni)], capture_output=True, check=True)
        subprocess.run(['git', '-C', str(self.giovanni), 'add', self.page], capture_output=True, check=True)
        index = (self.giovanni / '.git/index').read_bytes()
        head = (self.giovanni / '.git/HEAD').read_bytes()
        self.edit(self.giovanni, 'Riga 5.', 'Un’altra revisione.')
        self.ok('put', self.giovanni)
        self.assertEqual(index, (self.giovanni / '.git/index').read_bytes())
        self.assertEqual(head, (self.giovanni / '.git/HEAD').read_bytes())

    def test_concurrent_remote_upload_is_rejected_without_changing_local_files(self):
        self.edit(self.marta, 'Riga 20.', 'Marta condivide.')
        before = self.working_files(self.marta)
        state = (self.marta / c.STATE).read_bytes()
        original_git = c.git
        injected = False
        def racing_git(*args, **kwargs):
            nonlocal injected
            if args and args[0] == 'push' and not injected:
                injected = True
                self.edit(self.giovanni, 'Riga 1.', 'Giovanni arriva prima.')
                self.ok('put', self.giovanni)
            return original_git(*args, **kwargs)
        with patch.object(c, 'git', side_effect=racing_git):
            result, output = self.invoke('put', self.marta)
        self.assertEqual(result, 2, output)
        self.assertIn('cambiata', output)
        self.assertEqual(before, self.working_files(self.marta))
        self.assertEqual(state, (self.marta / c.STATE).read_bytes())
        self.ok('put', self.marta)
        self.ok('get', self.giovanni)
        self.assertIn('Marta condivide.', (self.giovanni / self.page).read_text(encoding='utf-8'))
        self.assertIn('Giovanni arriva prima.', (self.marta / self.page).read_text(encoding='utf-8'))

    def test_get_rejects_another_site_without_changing_connection(self):
        before = self.working_files(self.marta)
        state = (self.marta / c.STATE).read_bytes()
        result, output = self.invoke('get', self.marta, site_id='altro')
        self.assertEqual(result, 2, output)
        self.assertIn('già collegata', output)
        self.assertEqual(before, self.working_files(self.marta))
        self.assertEqual(state, (self.marta / c.STATE).read_bytes())

    def test_failed_application_restores_sources_and_state(self):
        (self.giovanni / 'media/shared.bin').unlink()
        self.edit(self.giovanni, 'Riga 2.', 'Nuova apertura.')
        self.ok('put', self.giovanni)
        before = self.working_files(self.marta)
        state = (self.marta / c.STATE).read_bytes()
        original_unlink = Path.unlink
        failed = False
        def fail_once(path, *args, **kwargs):
            nonlocal failed
            if path == (self.marta / 'media/shared.bin').resolve() and not failed:
                failed = True
                raise OSError('simulated write failure')
            return original_unlink(path, *args, **kwargs)
        with patch.object(Path, 'unlink', fail_once):
            result, output = self.invoke('get', self.marta)
        self.assertEqual(result, 2, output)
        self.assertTrue(failed)
        self.assertEqual(before, self.working_files(self.marta))
        self.assertEqual(state, (self.marta / c.STATE).read_bytes())
        self.ok('get', self.marta)
        self.assertFalse((self.marta / 'media/shared.bin').exists())
        self.assertIn('Nuova apertura.', (self.marta / self.page).read_text(encoding='utf-8'))

    def test_files_outside_site_sources_remain_in_remote_repository(self):
        remote = self.head().decode().strip()
        commit = c.commit_snapshot(self.remote, remote, {}, {'README.txt': b'Team notes'},
                                   name='Admin', email='admin@example.test', message='Repository notes')
        c.git('update-ref', 'refs/heads/main', commit, repo=self.remote)
        self.edit(self.marta, 'Riga 15.', 'Contenuto aggiornato.')
        self.ok('put', self.marta)
        head = self.head().decode().strip()
        self.assertEqual(c.blob(self.remote, head, 'README.txt'), b'Team notes')
        self.assertFalse((self.marta / 'README.txt').exists())

    def test_two_sites_share_one_repository_without_overwriting_each_other(self):
        other = self.root / 'Altro sito'
        other.mkdir()
        self.ok_cli(other, 'init', '--yes', '--id', 'altro', '--name', 'Altro sito',
                    '--url', 'https://altro.test', '--agent', 'none', '--offline')
        site_tree = c.git('rev-parse', 'refs/heads/main:sites/miosito', repo=self.remote).stdout
        self.ok('put', other)
        self.assertEqual(c.git('rev-parse', 'refs/heads/main:sites/miosito', repo=self.remote).stdout, site_tree)
        self.ok('register', other)
        output = self.ok('list')
        self.assertIn('miosito', output)
        self.assertIn('altro', output)
        catalog_before = c.git('show', 'refs/heads/main:sites.json', repo=self.remote).stdout
        other_tree = c.git('rev-parse', 'refs/heads/main:sites/altro', repo=self.remote).stdout
        self.assertIn('allineata', self.ok('status', self.marta))
        self.edit(self.marta, 'Riga 9.', 'Marta modifica solo miosito.')
        self.ok('put', self.marta)
        self.assertEqual(c.git('rev-parse', 'refs/heads/main:sites/altro', repo=self.remote).stdout, other_tree)
        self.assertEqual(c.git('show', 'refs/heads/main:sites.json', repo=self.remote).stdout, catalog_before)
        self.assertFalse((self.marta / 'sites').exists())
        self.assertFalse((self.marta / 'sites.json').exists())
        opened = self.root / 'Marta altro'
        opened.mkdir()
        self.ok('get', opened, config=self.config_m, site_id='altro')
        self.assertEqual(c.state_for(opened)['path'], 'sites/altro')
        self.assertNotIn('Marta modifica solo miosito.', (opened / self.page).read_text(encoding='utf-8'))
        content = c.git('show', 'refs/heads/main:sites/miosito/' + self.page, repo=self.remote).stdout.decode()
        self.assertIn('Marta modifica solo miosito.', content)

    def test_source_deletion_in_one_site_preserves_sibling_site(self):
        remote = self.head().decode().strip()
        marker = {'sites/altro/marker.txt': b'Keep the other site'}
        commit = c.commit_snapshot(self.remote, remote, {}, marker, name='Admin',
                                   email='admin@example.test', message='Other site')
        c.git('update-ref', 'refs/heads/main', commit, repo=self.remote)
        (self.giovanni / 'media/shared.bin').unlink()
        self.ok('put', self.giovanni)
        self.assertEqual(c.git('show', 'refs/heads/main:sites/altro/marker.txt', repo=self.remote).stdout,
                         b'Keep the other site')
        self.assertFalse(c.has_blob(self.remote, self.head().decode().strip(), 'sites/miosito/media/shared.bin'))

    @unittest.skipIf(os.name == 'nt', 'POSIX symlinks')
    def test_symlink_and_remote_failure_preserve_sources(self):
        outside = self.root / 'outside.txt'
        outside.write_text('Outside source', encoding='utf-8')
        (self.marta / 'media/link.txt').symlink_to(outside)
        before = self.head()
        result, _ = self.invoke('put', self.marta)
        self.assertEqual(result, 2)
        self.assertEqual(before, self.head())
        self.assertEqual(outside.read_text(encoding='utf-8'), 'Outside source')
        (self.marta / 'media/link.txt').unlink()
        c.git('config', 'remote.unused.url', 'https://example.test', repo=self.marta / c.REPO)
        state = json.loads((self.marta / c.STATE).read_text(encoding='utf-8'))
        state['remote'] = str(self.root / 'absent.git')
        (self.marta / c.STATE).write_bytes(c.encoded(state))
        before = self.working_files(self.marta)
        result, output = self.invoke('get', self.marta)
        self.assertEqual(result, 2, output)
        self.assertEqual(before, self.working_files(self.marta))


@unittest.skipUnless(shutil.which('git'), 'Git is required for collaboration')
class CollaborationCatalogTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='websmith catalog ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.remote = self.root / 'remote.git'
        self.repo = self.root / 'catalog.git'
        c.init_repo(self.remote)
        c.init_repo(self.repo)
        c.git('config', 'uploadpack.allowFilter', 'true', repo=self.remote)
        self.site = dict(id='miosito', name='Il mio sito', url='https://miosito.it', path='sites/miosito')
        self.files = {'sites.json': c.encoded(dict(version=1, sites=[self.site])),
                      'sites/miosito/media/image.bin': b'Site image data'}
        old = {'sites/miosito/media/removed.bin': b'Old image data'}
        self.previous = c.commit_snapshot(self.remote, None, {}, old, 'Test', 'test@example.test', 'Old version')
        self.commit = c.commit_snapshot(self.remote, self.previous, old, self.files,
                                        'Test', 'test@example.test', 'Current version')
        c.git('update-ref', 'refs/heads/main', self.commit, repo=self.remote)

    def local_objects(self):
        # Enumerating stored objects does not lazily fetch missing objects.
        return set(c.git('cat-file', '--batch-all-objects', '--batch-check=%(objectname)',
                         repo=self.repo).stdout.decode().splitlines())

    def test_catalog_fetch_reads_catalog_without_site_files_or_history(self):
        remote_config = (self.remote / 'config').read_bytes()
        commit = c.fetch(self.repo, self.remote.as_uri(), 'main', catalog_only=True)
        self.assertEqual(commit, self.commit)
        self.assertEqual(c.catalog_entries(self.repo, commit), [self.site])
        objects = self.local_objects()
        catalog_blob = c.git('rev-parse', self.commit + ':sites.json', repo=self.remote).stdout.decode().strip()
        site_blob = c.git('rev-parse', self.commit + ':sites/miosito/media/image.bin',
                          repo=self.remote).stdout.decode().strip()
        self.assertIn(catalog_blob, objects)
        self.assertNotIn(site_blob, objects)
        self.assertNotIn(self.previous, objects)
        self.assertEqual((self.repo / 'shallow').read_text().strip(), self.commit)
        self.assertEqual((self.remote / 'config').read_bytes(), remote_config)

    def test_server_without_filter_support_still_returns_catalog(self):
        c.git('config', 'uploadpack.allowFilter', 'false', repo=self.remote)
        commit = c.fetch(self.repo, self.remote.as_uri(), 'main', catalog_only=True)
        self.assertEqual(c.catalog_entries(self.repo, commit), [self.site])
        self.assertNotIn(self.previous, self.local_objects())

    def test_missing_catalog_does_not_download_site_files(self):
        files = {name: data for name, data in self.files.items() if name != 'sites.json'}
        commit = c.commit_snapshot(self.remote, self.commit, self.files, files,
                                  'Test', 'test@example.test', 'Remove catalog')
        c.git('update-ref', 'refs/heads/main', commit, repo=self.remote)
        fetched = c.fetch(self.repo, self.remote.as_uri(), 'main', catalog_only=True)
        self.assertEqual(c.catalog_entries(self.repo, fetched), [])
        site_blob = c.git('rev-parse', commit + ':sites/miosito/media/image.bin',
                          repo=self.remote).stdout.decode().strip()
        self.assertNotIn(site_blob, self.local_objects())

    def test_site_fetch_keeps_history_but_only_materializes_selected_blobs_and_pushes(self):
        extra = {'sites/othersite/media/other.bin': b'Unrelated site image',
                 'sites/miosito/media/image.bin': b'New image'}
        files = dict(self.files, **extra)
        latest = c.commit_snapshot(self.remote, self.commit, self.files, files,
                                   'Test', 'test@example.test', 'Another site')
        c.git('update-ref', 'refs/heads/main', latest, repo=self.remote)
        commit = c.fetch(self.repo, self.remote.as_uri(), 'main', site_only=True)
        self.assertEqual(commit, latest)
        self.assertIn(self.previous, self.local_objects())
        self.assertFalse((self.repo / 'shallow').exists())
        selected = c.Selection({'media'}, set())
        self.assertEqual(c.remote_snapshot(self.repo, commit, selected, 'sites/miosito'),
                         {'media/image.bin': b'New image'})
        unrelated = c.git('rev-parse', latest + ':sites/othersite/media/other.bin',
                          repo=self.remote).stdout.decode().strip()
        old_image = c.git('rev-parse', self.commit + ':sites/miosito/media/image.bin',
                          repo=self.remote).stdout.decode().strip()
        self.assertNotIn(unrelated, self.local_objects())
        self.assertNotIn(old_image, self.local_objects())
        with patch.object(c, 'run_transfer', wraps=c.run_transfer) as transfer:
            c.fetch(self.repo, self.remote.as_uri(), 'main', site_only=True)
            c.remote_snapshot(self.repo, commit, selected, 'sites/miosito')
        # Neither metadata nor unchanged selected blobs need to be fetched again.
        self.assertEqual(transfer.call_count, 0)
        prepared = c.commit_snapshot(self.repo, commit, {'media/image.bin': b'New image'},
                                     {'media/image.bin': b'My edit'}, 'Test', 'test@example.test',
                                     'Edit', prefix='sites/miosito')
        c.push(self.repo, self.remote.as_uri(), prepared, 'main')
        self.assertEqual(c.blob(self.remote, prepared, 'sites/othersite/media/other.bin'),
                         b'Unrelated site image')
        self.assertEqual(c.blob(self.remote, prepared, 'sites/miosito/media/image.bin'), b'My edit')
        self.assertNotIn(unrelated, self.local_objects())
        self.assertEqual(c.git('merge-base', '--is-ancestor', self.previous, prepared,
                               repo=self.repo, check=False).returncode, 0)
        # A subsequent update receives changes only for the selected site.
        update = c.commit_snapshot(self.remote, prepared,
                                   {'sites/miosito/media/image.bin': b'My edit'},
                                   {'sites/miosito/media/image.bin': b'Team edit'}, 'Test', 'test@example.test', 'Update')
        c.git('update-ref', 'refs/heads/main', update, repo=self.remote)
        fetched = c.fetch(self.repo, self.remote.as_uri(), 'main', site_only=True)
        self.assertEqual(c.remote_snapshot(self.repo, fetched, selected, 'sites/miosito'),
                         {'media/image.bin': b'Team edit'})
        self.assertNotIn(unrelated, self.local_objects())

    def test_site_fetch_falls_back_when_server_cannot_filter(self):
        c.git('config', 'uploadpack.allowFilter', 'false', repo=self.remote)
        commit = c.fetch(self.repo, self.remote.as_uri(), 'main', site_only=True)
        self.assertEqual(commit, self.commit)
        self.assertIn(self.previous, self.local_objects())
        self.assertEqual(c.remote_snapshot(self.repo, commit, c.Selection({'media'}, set()), 'sites/miosito'),
                         {'media/image.bin': b'Site image data'})

    def test_regular_fetch_keeps_history_and_site_files(self):
        c.fetch(self.repo, self.remote.as_uri(), 'main')
        self.assertIn(self.previous, self.local_objects())
        self.assertFalse((self.repo / 'shallow').exists())
        self.assertEqual(c.blob(self.repo, self.commit, 'sites/miosito/media/image.bin'),
                         self.files['sites/miosito/media/image.bin'])


class CollaborationCleanupTests(unittest.TestCase):
    def test_readonly_git_objects_are_removed_with_windows_unlink_rules(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder) / 'repository.git'
            packed = repo / 'objects/pack/pack-example.pack'
            packed.parent.mkdir(parents=True)
            packed.write_bytes(b'Git object data')
            packed.chmod(stat.S_IRUSR)
            original_unlink = os.unlink

            def windows_unlink(name, *args, **kwargs):
                if Path(name).name == packed.name and not packed.stat().st_mode & stat.S_IWUSR:
                    raise PermissionError(errno.EACCES, 'Read-only object', str(packed))
                return original_unlink(name, *args, **kwargs)

            with patch.object(c.os, 'unlink', side_effect=windows_unlink):
                # This is the old cleanup's failure on Windows.
                with self.assertRaises(PermissionError):
                    shutil.rmtree(repo)
                self.assertTrue(repo.exists())
                c.remove_repository(repo)
            self.assertFalse(repo.exists())

    def test_other_cleanup_errors_are_reported_without_changing_files(self):
        for error in (PermissionError(errno.EACCES, 'Access denied'), OSError(errno.EIO, 'I/O error')):
            with self.subTest(error=error), tempfile.TemporaryDirectory() as folder:
                repo = Path(folder) / 'repository.git'
                repo.mkdir()
                target = repo / 'config'
                target.write_bytes(b'Keep this file')
                mode = target.stat().st_mode
                original_unlink = os.unlink

                def failing_unlink(name, *args, **kwargs):
                    if Path(name).name == target.name:
                        raise error
                    return original_unlink(name, *args, **kwargs)

                with patch.object(c.os, 'unlink', side_effect=failing_unlink):
                    with self.assertRaises(type(error)):
                        c.remove_repository(repo)
                self.assertEqual(target.read_bytes(), b'Keep this file')
                self.assertEqual(target.stat().st_mode, mode)


class CollaborationPushTests(unittest.TestCase):
    remote = 'https://example.test/team/sites.git'
    repo = Path('/internal/repository.git')
    rpc_failure = subprocess.CompletedProcess(['git', 'push'], 1, b'',
        b'error: RPC failed; HTTP 400 curl 22 The requested URL returned error: 400\n'
        b'send-pack: unexpected disconnect while reading sideband packet\n'
        b'fatal: the remote end hung up unexpectedly\nEverything up-to-date\n')

    def test_successful_push_does_not_allocate_larger_buffer(self):
        success = subprocess.CompletedProcess(['git', 'push'], 0, b'', b'')
        with patch.object(c.subprocess, 'run', return_value=success) as run:
            self.assertIs(c.push(self.repo, self.remote, 'abc123', 'main'), success)
        run.assert_called_once()
        self.assertNotIn('http.postBuffer=268435456', run.call_args.args[0])

    def test_http_400_retries_same_commit_with_command_scoped_buffer(self):
        success = subprocess.CompletedProcess(['git', 'push'], 0, b'', b'')
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch.object(c.subprocess, 'run',
                side_effect=[self.rpc_failure, success]) as run:
            self.assertIs(c.push(self.repo, self.remote, 'abc123', 'main'), success)
        self.assertEqual(run.call_count, 2)
        first, retry = [call.args[0] for call in run.call_args_list]
        self.assertEqual(first[-3:], ['push', self.remote, 'abc123:refs/heads/main'])
        position = retry.index('http.postBuffer=268435456')
        self.assertEqual(retry[position - 1], '-c')
        self.assertEqual(retry[:position - 1] + retry[position + 1:], first)
        self.assertIn('Riprovo una volta', output.getvalue())

    def test_failed_retry_still_reports_failure_despite_up_to_date_output(self):
        with contextlib.redirect_stdout(io.StringIO()), patch.object(c.subprocess, 'run',
                return_value=self.rpc_failure) as run:
            with self.assertRaises(c.GitError) as caught:
                c.push(self.repo, self.remote, 'abc123', 'main')
        self.assertEqual(run.call_count, 2)
        self.assertIn('HTTP 400', str(caught.exception))
        self.assertEqual(caught.exception.result.returncode, 1)

    def test_other_errors_and_non_https_remotes_are_not_retried(self):
        for remote, detail in (
            (self.remote, b'fatal: Authentication failed'),
            (self.remote, b'error: RPC failed; HTTP 403 curl 22'),
            (self.remote, b'error: RPC failed; HTTP 500 curl 22'),
            (self.remote, b'fatal: Could not resolve host: example.test'),
            (self.remote, b'! [rejected] main -> main (non-fast-forward)'),
            (self.remote, b'! [remote rejected] main -> main (protected branch hook declined)'),
            ('git@example.test:team/sites.git', self.rpc_failure.stderr),
            ('/local/sites.git', self.rpc_failure.stderr),
        ):
            with self.subTest(remote=remote, detail=detail):
                failure = subprocess.CompletedProcess(['git', 'push'], 1, b'', detail)
                with patch.object(c.subprocess, 'run', return_value=failure) as run:
                    with self.assertRaises(c.GitError):
                        c.push(self.repo, remote, 'abc123', 'main')
                run.assert_called_once()


class CollaborationTransferTests(unittest.TestCase):
    def transfer(self, code, *, idle=1, total=8):
        with patch.object(c, 'TRANSFER_IDLE_TIMEOUT', idle), patch.object(c, 'TRANSFER_TIMEOUT', total):
            return c.run_transfer([sys.executable, '-u', '-c', code], os.environ, None, 'fetch')

    def test_slow_active_transfer_is_not_interrupted_and_reports_progress(self):
        code = ("import sys,time; "
                "[(sys.stderr.write(f'Receiving objects: {i*25}% ({i}/4), 1.25 MiB | 1.25 MiB/s\\r'), "
                "sys.stderr.flush(), time.sleep(.4)) for i in range(1,5)]; "
                "sys.stderr.write('Receiving objects: 100% (4/4), 5.00 MiB | 1.25 MiB/s, done.\\n'); "
                "sys.stderr.write('secret-token=do-not-display\\n'); print('ok')")
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            result = self.transfer(code)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b'ok', result.stdout)
        self.assertIn('100%', output.getvalue())
        self.assertIn('1.25 MiB/s', output.getvalue())
        self.assertNotIn('do-not-display', output.getvalue())

    def test_inactive_transfer_is_interrupted(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(c.TransferTimeout, 'non mostra attività da 0.4 secondi'):
                self.transfer('import time; time.sleep(10)', idle=.4)

    def test_active_transfer_has_a_total_deadline(self):
        code = "import sys,time; [(sys.stderr.write('Receiving objects: 1% (1/100)\\r'), sys.stderr.flush(), time.sleep(.1)) for _ in range(100)]"
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(c.TransferTimeout, 'limite di 0.8 secondi'):
                self.transfer(code, idle=2, total=.8)

    def test_git_fetch_explicitly_requests_progress(self):
        completed = subprocess.CompletedProcess(['git'], 0, b'', b'')
        with patch.object(c, 'run_transfer', return_value=completed) as transfer:
            c.git('fetch', 'origin', 'main')
        command = transfer.call_args.args[0]
        self.assertIn('--progress', command)
        self.assertIn('origin', command)


class CollaborationInputTests(unittest.TestCase):
    def test_git_timeout_identifies_operation_without_leaking_arguments_or_stderr(self):
        for action in ('ls-remote', 'cat-file'):
            expired = subprocess.TimeoutExpired(['git', action, 'sensitive-argument'], 90,
                                                 stderr=b'sensitive-stderr')
            with self.subTest(action=action), patch.object(c.subprocess, 'run', side_effect=expired):
                with self.assertRaises(c.CollaborationError) as caught:
                    c.git(action, 'sensitive-argument')
                message = str(caught.exception)
                self.assertIn('«' + action + '»', message)
                self.assertIn('90 secondi', message)
                self.assertIn('lavoro locale è conservato', message)
                self.assertNotIn('sensitive', message)

    def test_valid_branch_does_not_need_an_extra_git_probe(self):
        success = subprocess.CompletedProcess(['git'], 0, b'main\n', b'')
        with patch.object(c.subprocess, 'run', return_value=success) as run:
            self.assertEqual(c.branch_name('main'), 'main')
        run.assert_called_once()

    def test_invalid_branch_is_reported_when_git_works(self):
        invalid = subprocess.CompletedProcess(['git'], 128, b'', b'fatal: not a valid branch name')
        available = subprocess.CompletedProcess(['git'], 0, b'git version 2.50.0\n', b'')
        with patch.object(c.subprocess, 'run', side_effect=[invalid, available]):
            with self.assertRaisesRegex(c.CollaborationError, 'Nome della versione condivisa non valido'):
                c.branch_name('invalid..branch')

    def test_first_list_reports_broken_git_before_starting_login(self):
        from websmith import onboarding
        from websmith.engine import build_parser
        for code in (1, 72, 128):
            with self.subTest(code=code), tempfile.TemporaryDirectory() as folder:
                config = Path(folder) / 'personal.json'
                args = build_parser().parse_args(['collab', '--config', str(config), 'list'])
                broken = subprocess.CompletedProcess(['git'], code, b'',
                    b'xcrun: error: invalid active developer path, missing xcrun')
                output = io.StringIO()
                with patch.object(c.subprocess, 'run', return_value=broken), \
                     patch.object(onboarding, 'ensure_access') as access, \
                     contextlib.redirect_stdout(output):
                    self.assertEqual(c.command_collaboration(args), 2)
                self.assertIn('Git è presente ma non riesce ad avviarsi', output.getvalue())
                self.assertIn('invalid active developer path', output.getvalue())
                self.assertNotIn('Nome della versione condivisa non valido', output.getvalue())
                access.assert_not_called()
                self.assertFalse(config.exists())

    def test_missing_git_is_reported_as_missing(self):
        with patch.object(c.subprocess, 'run', side_effect=FileNotFoundError):
            with self.assertRaisesRegex(c.CollaborationError, 'Git non è disponibile'):
                c.branch_name('main')

    def test_other_branch_check_failures_preserve_git_diagnostic(self):
        failure = subprocess.CompletedProcess(['git'], 1, b'', b'error: cannot read system config')
        available = subprocess.CompletedProcess(['git'], 0, b'git version 2.50.0\n', b'')
        with patch.object(c.subprocess, 'run', side_effect=[failure, available]):
            with self.assertRaisesRegex(c.GitError, 'cannot read system config'):
                c.branch_name('main')

    def test_cli_has_only_new_transfer_commands_and_rejects_destination(self):
        from websmith.engine import build_parser
        parser = build_parser()
        for arguments in (['collaboration', 'open', 'miosito'],
                          ['collaboration', 'sync'], ['collaboration', 'share'], ['collaboration', 'connect'],
                          ['collaboration', 'get', 'miosito', '--destination', 'somewhere']):
            with self.subTest(arguments=arguments), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    parser.parse_args(arguments)
                self.assertEqual(caught.exception.code, 2)
        args = parser.parse_args(['collab', 'get', 'miosito', '--dry-run', '--no-login'])
        self.assertEqual(args.collaboration_action, 'get')
        self.assertTrue(args.dry_run)
        args = parser.parse_args(['collaboration', 'put', '--message', 'Changed', '--dry-run'])
        self.assertEqual(args.message, 'Changed')
        self.assertTrue(args.dry_run)

    def test_git_failure_reports_operation_and_original_cause(self):
        result = subprocess.CompletedProcess(['git', 'push'], 128, b'',
                                             b'error: RPC failed; HTTP 400 curl 22\nfatal: the remote end hung up unexpectedly\n')
        with patch.object(c.subprocess, 'run', return_value=result):
            with self.assertRaises(c.GitError) as caught:
                c.git('push', 'https://example.test/team/sites.git', 'HEAD:refs/heads/main')
        message = str(caught.exception)
        self.assertIn('«push»: codice 128', message)
        self.assertIn('RPC failed; HTTP 400', message)
        self.assertIn('remote end hung up unexpectedly', message)
        self.assertIn('lavoro locale è conservato', message)

    def test_git_rejections_distinguish_concurrent_changes_from_server_rules(self):
        for reason, expected in (
            ('! [rejected] main -> main (fetch first)', 'è cambiata'),
            ('! [rejected] main -> main (non-fast-forward)', 'è cambiata'),
            ('! [remote rejected] main -> main (protected branch hook declined)', 'server ha rifiutato'),
            ('remote: File media/large.zip exceeds the file size limit\n! [remote rejected] main -> main (pre-receive hook declined)', 'server ha rifiutato'),
            ('fatal: Could not resolve host: github.com', 'non è raggiungibile'),
            ('remote: Write access to repository not granted.', 'Accesso alla condivisione non riuscito'),
        ):
            with self.subTest(reason=reason):
                result = subprocess.CompletedProcess(['git', 'push'], 1, b'', reason.encode())
                self.assertIn(expected, str(c.GitError(result)))

    def test_git_diagnostics_hide_credentials_and_limit_output(self):
        stderr = (b"fatal: unable to access 'https://user:my-password@example.test/private-token/repo?key=hidden': HTTP 400\n"
                  b'Authorization: Bearer bearer-value\n'
                  b'credential helper failed: inline-sensitive-value\n'
                  b'password=another-sensitive-value\n'
                  b'ghp_abcdefghijklmnopqrstuvwxyz\n'
                  b'github_pat_abcdefghijklmnopqrstuvwxyz\n'
                  b'error: RPC failed\n')
        result = subprocess.CompletedProcess(['git', 'push'], 128, b'', stderr)
        message = str(c.GitError(result))
        for value in ('my-password', 'private-token', 'hidden', 'bearer-value', 'inline-sensitive-value',
                      'another-sensitive-value', 'ghp_abcdefghijklmnopqrstuvwxyz', 'github_pat_abcdefghijklmnopqrstuvwxyz'):
            self.assertNotIn(value, message)
        self.assertIn('HTTP 400', message)
        self.assertIn('RPC failed', message)
        self.assertLessEqual(len(c.git_diagnostic(b'x' * 10_000 + b'\nline' * 100)), 8 * 501)

    def test_site_paths_cannot_overlap_or_escape_their_site(self):
        self.assertEqual(c.site_directory('miosito'), 'sites/miosito')
        for path in ('sites/altro', 'sites', '../outside', '/outside', 'sites/miosito/child', ''):
            with self.subTest(path=path), self.assertRaises(c.CollaborationError):
                c.site_directory('miosito', path)

    def test_remote_helpers_inline_credentials_and_path_traversal_are_rejected(self):
        for value in ('ext::sh -c something', '--upload-pack=anything',
                      'https://user:secret@example.test/repo', 'https://example.test/repo?token=secret'):
            with self.subTest(value=value), self.assertRaises(c.CollaborationError):
                c.remote_address(value)
        for value in ('../outside', '/outside', '.git/config', 'a/../../outside', 'a\\b', 'a\nfile'):
            with self.subTest(value=value):
                if value == '.git/config':
                    self.assertTrue(c.private_path(value))
                else:
                    with self.assertRaises(c.CollaborationError):
                        c.relative_name(value)
