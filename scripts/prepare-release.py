"""Download and verify all GitHub CI assets for the current, pushed commit.

Requires GitHub CLI authenticated on the maintainer's computer. Never publishes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import tomllib

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = 'techreloaded-ar/websmith-cli'
TARGETS = ('darwin-arm64', 'darwin-x64', 'linux-x64', 'win32-x64')
WORKFLOWS = ('check.yml', 'native.yml')
TRANSIENT = ('http 502', 'http 503', 'http 504', 'timeout', 'timed out', 'connection reset')


def command(*args, retry=False):
    for attempt in range(5 if retry else 1):
        result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=300)
        if not result.returncode:
            return result.stdout
        error = result.stderr.strip()
        if not retry or not any(word in error.lower() for word in TRANSIENT) or attempt == 4:
            raise RuntimeError(error or 'Comando non riuscito: ' + args[0])
        print('GitHub temporaneamente non disponibile; riprovo…', flush=True)
        time.sleep(5 * (attempt + 1))


def verified_runs(commit):
    deadline = time.monotonic() + 3600
    runs = {}
    while time.monotonic() < deadline:
        for workflow in WORKFLOWS:
            payload = command('gh', 'run', 'list', '--repo', REPOSITORY,
                              '--workflow', workflow, '--commit', commit, '--branch', 'main',
                              '--limit', '10', '--json', 'databaseId,headSha,status,conclusion,displayTitle',
                              retry=True)
            matches = [run for run in json.loads(payload) if run['headSha'] == commit]
            if not matches:
                runs.pop(workflow, None)
                print(f'{workflow}: attendo il workflow per {commit[:7]}…', flush=True)
                continue
            run = max(matches, key=lambda item: item['databaseId'])
            print(f'{workflow} #{run["databaseId"]}: {run["status"]} {run["conclusion"]}', flush=True)
            if run['status'] == 'completed' and run['conclusion'] != 'success':
                raise RuntimeError(f'Workflow non riuscito: https://github.com/{REPOSITORY}/actions/runs/{run["databaseId"]}')
            if run['status'] == 'completed':
                runs[workflow] = run['databaseId']
            else:
                runs.pop(workflow, None)
        if len(runs) == len(WORKFLOWS):
            return runs
        time.sleep(20)
    raise RuntimeError('Controlli GitHub non terminati entro un’ora. Ripetere dopo il completamento.')


def verify_assets(folder, targets=TARGETS):
    checksums = []
    for target in targets:
        archive = folder / f'websmith-{target}.zip'
        checksum = folder / f'websmith-{target}.sha256'
        with archive.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if checksum.read_text(encoding='utf-8').split() != [digest, archive.name]:
            raise ValueError(f'Checksum non valido: {archive.name}')
        checksums.append(f'{digest}  {archive.name}\n')
    (folder / 'SHA256SUMS').write_text(''.join(checksums), encoding='utf-8')
    shutil.copyfile(ROOT / 'setup.sh', folder / 'setup.sh')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-windows', action='store_true', help='Prepara solo macOS e Linux x64')
    options = parser.parse_args()
    targets = tuple(target for target in TARGETS if not (options.skip_windows and target.startswith('win32-')))
    version = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    tag = 'v' + version
    if command('git', 'status', '--porcelain', '--untracked-files=no').strip():
        raise RuntimeError('Completare il commit delle modifiche prima di preparare la release.')
    commit = command('git', 'rev-parse', 'HEAD').strip()
    remote = command('git', 'ls-remote', 'origin', 'refs/heads/main').split()
    if not remote or remote[0] != commit:
        raise RuntimeError('Il commit locale non coincide con origin/main: fare push del commit da verificare.')
    destination = ROOT / 'dist' / tag / 'release'
    if destination.exists():
        raise RuntimeError(f'La distribuzione esiste già: {destination}. Verificarla o spostarla prima di riprovare.')
    command('gh', 'auth', 'status', '--hostname', 'github.com')
    runs = verified_runs(commit)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='prepare-', dir=destination.parent) as temporary:
        staged = Path(temporary) / 'release'
        staged.mkdir()
        for target in targets:
            downloaded = Path(temporary) / target
            command('gh', 'run', 'download', str(runs['native.yml']), '--repo', REPOSITORY,
                    '--name', f'native-{target}', '--dir', str(downloaded), retry=True)
            for suffix in ('.zip', '.sha256'):
                asset = f'websmith-{target}{suffix}'
                shutil.copyfile(downloaded / asset, staged / asset)
        verify_assets(staged, targets)
        staged.rename(destination)
    print(f'Distribuzione pronta: {destination}\nTag: {tag}\nCommit verificato: {commit}', flush=True)
    print(f'Pubblicare la release su questo commit allegando tutti gli {2 * len(targets) + 2} asset.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        raise SystemExit(f'Preparazione interrotta: {error}') from None
