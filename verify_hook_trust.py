"""Report saved trust through a fresh standalone Codex process. Executes no prompts."""
import json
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


if __name__ == '__main__':
    home = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex'))
    launcher = home / 'toolchains/ai-work-skills-cli/Codex-Local.cmd'
    hooks = read_hooks(launcher)
    ready = 0
    for hook in hooks:
        status = hook['trustStatus'] if hook['enabled'] else 'disabled'
        ready += status == 'trusted'
        print(status, hook['eventName'], hook['pluginId'] or 'user', ':'.join(hook['key'].split(':')[-2:]))
    print(f'Enabled and trusted: {ready}/{len(hooks)}. Reference profile: 12.')
    if not hooks or ready != len(hooks):
        raise SystemExit(1)
