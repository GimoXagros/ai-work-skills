"""Install the Windows x64 standalone CLI and optionally restore the tested hook profile."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import urllib.request
from datetime import datetime, timezone

from setup_integrations import ROOT, read_lock, run

HOOK_URL = ('https://raw.githubusercontent.com/thedotmack/claude-mem/'
            'b7bdad16b58dbafc71c90b993cfcb1de289ed808/plugin/hooks/codex-hooks.json')
HOOK_SHA256 = '5d8f07171b7895799028692ae3f05aa6063271ea32614f1e87f36914bc8615d0'


def install_cli(home):
    tools = home / 'toolchains'
    bootstrap = read_lock()['bootstrap']
    node = tools / ('node-v' + bootstrap['node']['version'] + '-win-x64')
    bun = tools / ('bun-' + bootstrap['bun']['version']) / 'bun-windows-x64'
    npm = node / 'npm.cmd'
    if not npm.is_file() or not (bun / 'bun.exe').is_file():
        raise SystemExit('Run python setup_integrations.py --install first.')
    target = tools / 'ai-work-skills-cli'
    target.mkdir(exist_ok=True)
    source = ROOT / 'tools/cli'
    digest = hashlib.sha256((source / 'package-lock.json').read_bytes()).hexdigest()[:16]
    package = target / digest
    binary = Path('node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin/codex.exe')
    if not package.exists():
        with tempfile.TemporaryDirectory(dir=target) as folder:
            staging = Path(folder) / 'cli'
            staging.mkdir()
            for name in ('package.json', 'package-lock.json'):
                shutil.copy2(source / name, staging / name)
            run([npm, 'ci', '--prefix', staging, '--include=optional', '--ignore-scripts',
                 '--no-audit', '--no-fund'])
            run([staging / binary, '--version'])
            staging.rename(package)
    run([package / binary, '--version'])
    launcher = target / 'Codex-Local.cmd'
    lines = ['@echo off', 'setlocal', 'set "TERM=xterm-256color"']
    for name in ('CODEX_WINDOWS_REGISTERED_CORE', 'CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY',
                 'CODEX_APP_RUNTIME_CLI_PATH', 'CODEX_APP_TOOLS_PIPE_PATH',
                 'CODEX_INTERNAL_ORIGINATOR_OVERRIDE'):
        lines.append(f'set "{name}="')
    lines.append(f'set "PATH=%~dp0..\\{node.name};%~dp0..\\{bun.relative_to(tools)};%PATH%"')
    lines.append(f'"%~dp0{digest}\\{binary}" --no-daemon %*')
    with tempfile.NamedTemporaryFile(dir=target, mode='w', encoding='ascii', delete=False) as out:
        out.write('\n'.join(lines) + '\n')
    Path(out.name).replace(launcher)
    print('Launcher:', launcher)


def merge_memory_hooks(home, data):
    if hashlib.sha256(data).hexdigest() != HOOK_SHA256:
        raise ValueError('Unexpected Claude-Mem hook definitions')
    path = home / 'hooks.json'
    if path.is_symlink():
        raise ValueError('Refusing to replace a linked hooks.json')
    original = path.read_bytes() if path.exists() else None
    config = json.loads(original) if original is not None else {}
    hooks = config.setdefault('hooks', {})
    desired = json.loads(data)['hooks']
    missing = [(event, row) for event, rows in desired.items()
               for row in rows if row not in hooks.get(event, [])]
    if not missing:
        print('All seven Claude-Mem hooks already present.')
        return
    existing = json.dumps(hooks).lower()
    if 'claude-mem' in existing or 'claude_mem' in existing or 'worker-service.cjs' in existing:
        raise ValueError('Existing Claude-Mem hooks differ. Review them in /hooks before merging.')
    for event, row in missing:
        hooks.setdefault(event, []).append(row)
    with tempfile.NamedTemporaryFile(dir=home, mode='w', encoding='utf-8', delete=False) as out:
        json.dump(config, out, indent=2, ensure_ascii=False)
        out.write('\n')
    staged = Path(out.name)
    try:
        if (path.read_bytes() if path.exists() else None) != original:
            raise RuntimeError('hooks.json changed during setup')
        if original is not None:
            backup = home / 'integration-backups' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            backup.mkdir(parents=True)
            shutil.copy2(path, backup / path.name)
            print('Backup:', backup)
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)
    print('Review new hooks in /hooks. Trust is per user.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--memory-hooks', action='store_true', help='Add seven reviewed Claude-Mem hooks')
    args = parser.parse_args()
    home = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex')).resolve()
    install_cli(home)
    if args.memory_hooks:
        worker = Path.home() / '.claude/plugins/marketplaces/thedotmack/plugin/scripts/worker-service.cjs'
        if not worker.is_file():
            raise SystemExit('Install the official local Claude-Mem worker first.')
        with urllib.request.urlopen(HOOK_URL, timeout=30) as response:
            merge_memory_hooks(home, response.read())
