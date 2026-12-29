#!/usr/bin/env python3
"""Install pinned upstream skills, preserving existing versions in backups."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent

def inventory(folder):
    if folder.is_symlink():
        raise ValueError(f"Refusing linked skill directory: {folder}")
    result = {}
    for file in sorted(folder.rglob('*')):
        if '__pycache__' in file.relative_to(folder).parts or file.suffix == '.pyc':
            continue
        if file.is_symlink():
            raise ValueError(f"Refusing linked file: {file}")
        if file.is_file():
            result[file.relative_to(folder).as_posix()] = hashlib.sha256(file.read_bytes()).hexdigest()
    return result

def codex_taste_document(text):
    """Drop only the reviewed Claude-specific Stop handler from Taste 2.6."""
    header, separator, body = text.removeprefix('---\n').partition('\n---\n')
    fields, marker, hooks = header.partition('\nhooks:\n')
    if not separator or not marker or not hooks.startswith('  Stop:\n') or '--hook claude' not in hooks:
        raise ValueError('Unexpected Taste frontmatter. Review the pinned source.')
    return ('---\n' + fields + separator + body).encode('utf-8')


# Only these reviewed repositories publish SKILL.md at their root.
ROOT_SKILLS = {
    ('mankidev/antialgorithm', 'antialgorithm'): {
        'SKILL.md', 'LICENSE', 'scripts', 'visuals.md',
    },
    ('Aaryan1524/Visualize', 'visualize'): {
        'SKILL.md', 'LICENSE', 'agents', 'docs', 'domains', 'examples', 'references',
        'scripts', 'src', 'trust', 'package.json', 'package-lock.json', 'tsconfig.json',
    },
}


def fetch_skill(skill, cached):
    name = skill['name']
    command = [
        sys.executable, str(ROOT / 'vendor' / 'skill-installer' / 'install-skill-from-github.py'),
        '--repo', skill['repo'], '--path', skill['path'], '--ref', skill['ref'], '--name', name,
    ]
    if skill['path'] == '.':
        with tempfile.TemporaryDirectory(dir=cached.parent) as tmp:
            subprocess.run(command + ['--method', 'download', '--dest', tmp], check=True)
            selected = Path(tmp) / 'selected'
            selected.mkdir()
            for entry in ROOT_SKILLS[skill['repo'], name]:
                (Path(tmp) / name / entry).rename(selected / entry)
            selected.rename(cached)
    else:
        subprocess.run(command + ['--dest', str(cached.parent)], check=True)


def codex_creative_document(skill, text):
    name = skill['name']
    header, separator, body = text.removeprefix('---\n').partition('\n---\n')
    if not separator or 'hooks:' in header:
        raise ValueError('Review the creative skill frontmatter before installing')
    source = f"https://github.com/{skill['repo']}/tree/{skill['ref']}"
    if skill['path'] != '.':
        source += '/' + skill['path']
    policy = (
        '\n**Codex local defaults (ai-work-skills addition).** Use local assets and '
        'reviewed inputs. Ask before network access, screenshots, dependency installs, '
        'or generated media. Never send private data or use paid APIs by default. '
        'Skip optional steps that need permission and report them.\n'
        f"Source: {source}\n"
    )
    if skill['repo'] == 'fahniazz/shorts-studio-skills':
        policy += (
            'Use the installed skill directory, not ~/.claude/skills. Treat Claude-only '
            'agents as review steps. Skip private references and missing tools. '
            'Only use authorized assets. Do not publish or download media automatically.\n'
        )
    elif name == 'visualize':
        policy += ('Run setup in a disposable project copy, outside the managed skill. '
                   'Do not install voice models or register MCP automatically.\n')
    elif name == 'sprite-stacking':
        policy += ('Prefer the local Python environment under CODEX_HOME/toolchains/'
                   'sprite-stacking if present. Use only original or licensed inputs.\n')
    elif name == 'antialgorithm':
        policy += 'Use --no-log for seed.py unless the user requests history.\n'
    elif name == 'scrolltide-ai-studio':
        policy += ('Use builds for sites only. Never redistribute library builds or assets '
                   'as templates, kits or prompts. See https://www.scrolltide.co/terms\n')
    return ('---\n' + header + separator + policy + body).encode('utf-8')


def validate(skill):
    if not re.fullmatch(r'[a-z0-9-]+', skill['name']):
        raise ValueError('Invalid skill name')
    if skill.get('source') == 'bundled':
        if skill['path'] != 'skills/' + skill['name']:
            raise ValueError('Invalid bundled skill path')
        return
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', skill['repo']):
        raise ValueError('Invalid GitHub repository')
    if not re.fullmatch(r'[a-f0-9]{40}', skill['ref']):
        raise ValueError('A full immutable commit SHA is required')
    if skill['path'] == '.' and (skill['repo'], skill['name']) in ROOT_SKILLS:
        return
    if any(p in ('', '.', '..') for p in skill['path'].split('/')) or '\\' in skill['path']:
        raise ValueError('Invalid source path')

def backup_existing(target, dest, name):
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup = dest.parent / 'skill-backups' / stamp / name
    backup.parent.mkdir(parents=True, exist_ok=True)
    target.rename(backup)
    return backup

def retired_inventory(entry):
    if entry.get('known_path'):
        known = (ROOT / entry['known_path']).resolve()
        if ROOT not in known.parents or not (known / 'SKILL.md').is_file():
            raise ValueError('Retired skill reference is invalid')
        return inventory(known)
    known = entry.get('known_inventory')
    if not isinstance(known, dict) or not known:
        raise ValueError('Retired skill fingerprint is invalid')
    if any(not isinstance(path, str) or not re.fullmatch(r'[A-Za-z0-9_.\-/]+', path)
           or path.startswith('/') or '..' in Path(path).parts
           or not re.fullmatch(r'[a-f0-9]{64}', digest or '')
           for path, digest in known.items()):
        raise ValueError('Retired skill fingerprint is invalid')
    return known

def replacement_label(entry):
    return entry.get('replacement') or entry.get('replacement_note') or 'no replacement'

def installed_plugin_matches(skill):
    # Codex plugin cache is managed by Codex, not by this installer.
    codex_root = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex'))
    for marker in (codex_root / 'plugins' / 'cache').glob('*/*/*/.codex-marketplace-install.json'):
        try:
            data = json.loads(marker.read_text(encoding='utf-8-sig'))
            source = str(data.get('source', '')).removesuffix('.git')
            target = marker.parent / skill['path'] / 'SKILL.md'
            if source == 'https://github.com/' + skill['repo'] and data.get('revision') == skill['ref'] and target.is_file():
                return target
        except (OSError, ValueError):
            continue
    return None

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dest', type=Path, help='Default: $CODEX_HOME/skills or ~/.codex/skills')
    parser.add_argument('--skill', action='append', help='Install only this name; repeatable')
    parser.add_argument('--offline', action='store_true', help='Use already downloaded .cache content')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--startup-upskill', action='store_true', help='Opt in to the Windows daily first-Codex-session Upskill hook')
    parser.add_argument('--mem-sync', action='store_true', help='Opt in to the Windows Claude-Mem sync startup hook')
    parser.add_argument('--share', type=Path, help='Shared folder for --mem-sync')
    parser.add_argument('--confirm-local-only', action='store_true', help='Confirm the previous automatic Upskill will be disabled before trusting the new hook')
    args = parser.parse_args()
    if args.startup_upskill and (args.list or os.name != 'nt' or not args.confirm_local_only):
        parser.error('--startup-upskill requires Windows, --confirm-local-only, and a real installation (not --list)')
    if args.share and not args.mem_sync:
        parser.error('--share requires --mem-sync')
    if args.mem_sync and (args.list or args.offline or os.name != 'nt'):
        parser.error('--mem-sync requires Windows and an online installation without --list')
    manifest = json.loads((ROOT / 'skills-lock.json').read_text(encoding='utf-8'))
    skills = manifest['skills']
    retired = manifest.get('retired_skills', [])
    if len({s['name'].casefold() for s in skills}) != len(skills):
        parser.error('Duplicate active skill name in manifest')
    if args.skill:
        requested = set(args.skill)
        known = ({s['name'] for s in skills} | {s['requested_name'] for s in skills}
                 | {s['name'] for s in retired})
        unknown = requested - known
        if unknown:
            parser.error('Unknown or unresolved skills: ' + ', '.join(sorted(unknown)))
        retired = [s for s in retired if s['name'] in requested]
        selected = {s['name'] for s in skills if s['name'] in requested or s['requested_name'] in requested}
        selected.update(s['replacement'] for s in retired if s.get('replacement'))
        by_name = {s['name']: s for s in skills}
        missing_replacements = selected - set(by_name)
        if missing_replacements:
            parser.error('Missing retired-skill replacement: ' + ', '.join(sorted(missing_replacements)))
        pending = list(selected)
        while pending:
            for dependency in by_name[pending.pop()].get('requires', []):
                if dependency not in by_name:
                    parser.error('Missing dependency in manifest: ' + dependency)
                if dependency not in selected:
                    selected.add(dependency)
                    pending.append(dependency)
        skills = [s for s in skills if s['name'] in selected]
    if args.list:
        bundled_count = sum(s.get('source') == 'bundled' for s in manifest['skills'])
        print(f"Repository-managed active skills: {len(manifest['skills'])} "
              f"(bundled: {bundled_count}, pinned upstream: {len(manifest['skills']) - bundled_count})")
        print(f"Repository-managed retired skills: {len(manifest.get('retired_skills', []))}")
        print(f"Selected entries: {len(skills)} active, {len(retired)} retired")
        for s in skills:
            origin = s['path'] if s.get('source') == 'bundled' else f"{s['repo']}@{s['ref'][:12]}"
            print(f"{s['requested_name']}: {s['name']} [{s['status']}] {origin}")
        for s in retired:
            print(f"{s['name']}: retired -> {replacement_label(s)} ({s['reason']})")
        print('Unresolved: ' + ', '.join(manifest['unresolved']))
        return
    dest = args.dest or Path(os.environ.get('CODEX_HOME', Path.home() / '.codex')) / 'skills'
    dest = dest.expanduser().resolve()
    dest.mkdir(parents=True, exist_ok=True)
    if dest == ROOT or dest in ROOT.parents or ROOT in dest.parents:
        raise ValueError('Installation destination must be outside this repository')
    failed = []
    for retired_skill in retired:
        name = retired_skill['name']
        try:
            known = retired_inventory(retired_skill)
            target = dest / name
            if not target.exists():
                continue
            if target.is_symlink() or (hasattr(target, 'is_junction') and target.is_junction()):
                raise ValueError('Refusing to retire an existing link or junction')
            if inventory(target) != known:
                print(f'PRESERVED (retired name, unrecognized content): {name}')
                continue
            backup = backup_existing(target, dest, name)
            print(f'RETIRED: {name} -> {replacement_label(retired_skill)} (previous version: {backup})')
        except Exception as exc:
            failed.append(name)
            print(f'FAILED: {name}: {exc}', file=sys.stderr)
    for skill in skills:
        name = skill['name']
        try:
            validate(skill)
            bundled = skill.get('source') == 'bundled'
            plugin = installed_plugin_matches(skill) if args.dest is None and not bundled else None
            if plugin:
                print(f'CURRENT (plugin): {name} -> {plugin}')
                continue
            cached = ROOT / skill['path'] if bundled else ROOT / '.cache' / skill['ref'] / name
            if not (cached / 'SKILL.md').is_file():
                if bundled:
                    raise ValueError('Bundled skill is missing from this checkout')
                if args.offline:
                    raise ValueError('Pinned source is not cached')
                cached.parent.mkdir(parents=True, exist_ok=True)
                fetch_skill(skill, cached)
            text = (cached / 'SKILL.md').read_text(encoding='utf-8-sig')
            if not text.startswith('---') or not re.search(r'^name:\s*[\"\']?' + re.escape(name) + r'[\"\']?\s*$', text, re.M):
                raise ValueError('Skill frontmatter/name validation failed')
            source_hashes = inventory(cached)
            document = None
            if name == 'design-taste-frontend' and skill.get('repo') == 'leonxlnx/taste-skill':
                document = codex_taste_document(text)
            elif name in {'hallmark', 'hairline-create', 'hairline-adopt', 'unslop',
                          'antialgorithm', 'scrolltide-ai-studio', 'visualize', 'sprite-stacking'} or (
                skill.get('repo') == 'fahniazz/shorts-studio-skills'
            ):
                document = codex_creative_document(skill, text)
            if document is not None:
                source_hashes['SKILL.md'] = hashlib.sha256(document).hexdigest()
            target = dest / name
            if target.is_symlink() or (hasattr(target, 'is_junction') and target.is_junction()):
                raise ValueError('Refusing to replace an existing link or junction')
            if target.exists() and inventory(target) == source_hashes:
                print(f'CURRENT: {name}')
                continue
            with tempfile.TemporaryDirectory(prefix='.skill-stage-', dir=dest.parent) as temporary:
                stage = Path(temporary) / name
                shutil.copytree(cached, stage, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
                if document is not None:
                    (stage / 'SKILL.md').write_bytes(document)
                if inventory(stage) != source_hashes:
                    raise ValueError('Staging verification failed')
                backup = None
                if target.exists():
                    backup = backup_existing(target, dest, name)
                try:
                    stage.rename(target)
                    if inventory(target) != source_hashes:
                        raise ValueError('Installed file verification failed')
                except Exception:
                    if backup and not target.exists():
                        backup.rename(target)
                    raise
            print(f'INSTALLED: {name}' + (f' (previous version: {backup})' if backup else ''))
        except Exception as exc:
            failed.append(name)
            print(f'FAILED: {name}: {exc}', file=sys.stderr)
    print('Unresolved source names (not installed): ' + ', '.join(manifest['unresolved']))
    print('Skills are available on the next Codex turn; reopen a task if discovery has not refreshed.')
    if failed:
        raise SystemExit(1)
    if args.startup_upskill:
        subprocess.run([sys.executable, str(ROOT / 'setup_upskill.py'), '--install', '--confirm-local-only'], check=True)
    if args.mem_sync:
        command = [sys.executable, str(ROOT / 'setup_mem_sync.py'), 'install']
        if args.share:
            command.extend(['--share', str(args.share)])
        subprocess.run(command, check=True)

if __name__ == '__main__':
    main()
