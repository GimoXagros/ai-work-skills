"""Report saved trust through a fresh standalone Codex process. Executes no prompts."""
from contextlib import closing
from datetime import datetime
import json
import re
import sqlite3
import os
from pathlib import Path
import subprocess


def read_hooks(launcher):
    with subprocess.Popen([str(launcher), 'app-server'], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True, encoding='utf-8') as proc:
        try:
            for index, (method, params) in enumerate([
                ('initialize', {'clientInfo': {'name': 'hook-check', 'version': '1'},
                                'capabilities': {'experimentalApi': True}}),
                ('hooks/list', {}),
            ]):
                print(json.dumps({'id': index, 'method': method, 'params': params}),
                      file=proc.stdin, flush=True)
                for line in proc.stdout:
                    reply = json.loads(line)
                    if reply.get('id') == index:
                        if 'error' in reply:
                            raise RuntimeError(reply['error'])
                        break
                else:
                    raise RuntimeError('Codex closed before the hook query completed')
            return reply['result']['data'][0]['hooks']
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.terminate()


def recent_samples(db, since):
    """Count consecutive observed failures separately for each plugin and event."""
    rows = db.execute(
        "SELECT ts, thread_id, feedback_log_body FROM logs "
        "WHERE target='codex_hook_timing' AND ts>=? ORDER BY ts, id", (since,))
    samples = {}
    for ts, thread, body in rows:
        key = re.search(r'event="(SessionStart|UserPromptSubmit|SubagentStart)" '
                        r'source="plugin" plugin="(ecc|ponytail)"', body)
        if not key:
            continue
        if 'status=Completed failed=false' in body:
            failed = False
        elif 'failed=true' in body:
            failed = True
        else:
            continue
        event, plugin = key.groups()
        item = samples.setdefault((plugin, event), dict(total=0, failures=0, streak=set()))
        item['total'] += 1
        item['last'] = ts
        item['failed'] = failed
        if failed:
            item['failures'] += 1
            if thread:
                item['streak'].add(thread)
        else:
            item['streak'].clear()
    return samples


if __name__ == '__main__':
    home = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex'))
    launcher = home / 'toolchains/ai-work-skills-cli/Codex-Local.cmd'
    hooks = read_hooks(launcher)
    ready = 0
    for hook in hooks:
        status = hook['trustStatus'] if hook['enabled'] else 'disabled'
        ready += status == 'trusted'
        print(status, hook['eventName'], hook['pluginId'] or hook.get('statusMessage') or 'user', ':'.join(hook['key'].split(':')[-2:]))
    print(f'Enabled and trusted: {ready}/{len(hooks)}.')
    # Timing logs are sampled. Missing samples do not establish success.
    try:
        with closing(sqlite3.connect((home/'logs_2.sqlite').as_uri()+'?mode=ro', uri=True, timeout=2)) as db:
            samples = recent_samples(db, int(datetime.now().timestamp()) - 86400)
        print('Last 24h timing samples (local time):')
        for (plugin, event), item in sorted(samples.items()):
            last = datetime.fromtimestamp(item['last']).isoformat()
            state = 'completed' if not item['failed'] else 'failed'
            if len(item['streak']) >= 2:
                state = 'repeated failures across threads'
            print(plugin, event, f"{item['failures']}/{item['total']} failed, latest {last} {state}")
        if not samples:
            print('No matching timing samples.')
    except sqlite3.Error:
        print('Hook timing data unavailable.')
    if not hooks or ready != len(hooks):
        raise SystemExit(1)
