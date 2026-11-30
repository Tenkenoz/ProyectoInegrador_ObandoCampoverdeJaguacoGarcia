"""Aplica la política de protección con la sesión administrativa de gh."""

import json
import subprocess
from pathlib import Path

REPO = 'Tenkenoz/ProyectoInegrador_ObandoCampoverdeJaguacoGarcia'


def main():
    admin = subprocess.check_output(
        ['gh', 'api', f'repos/{REPO}', '--jq', '.permissions.admin'], text=True
    ).strip()
    if admin != 'true':
        raise SystemExit('La cuenta activa necesita permisos de administración.')
    template = Path(__file__).with_name('branch-protection.json').read_text(encoding='utf-8')
    for branch in ('dev', 'test', 'main'):
        body = json.loads(template)
        body['required_status_checks']['checks'][0]['context'] = f'DevSecOps gate ({branch})'
        subprocess.run(
            ['gh', 'api', '--method', 'PUT', f'repos/{REPO}/branches/{branch}/protection', '--input', '-'],
            input=json.dumps(body), text=True, check=True, stdout=subprocess.DEVNULL,
        )
        print(f'Protección aplicada a {branch}.')


if __name__ == '__main__':
    main()
