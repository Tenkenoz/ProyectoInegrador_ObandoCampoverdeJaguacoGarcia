"""Notifica con datos validados de un artefacto, sin ejecutar código del PR."""

import io
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen
from zipfile import ZipFile

MAX_BYTES = 8 * 1024 * 1024
RECOMMENDATIONS = {
    'A01:2025': 'Comprueba autorización y pertenencia del recurso.',
    'A05:2025': 'Separa los datos de las instrucciones mediante parámetros.',
    'API1:2023': 'Verifica el permiso sobre el objeto solicitado.',
    'API2:2023': 'Verifica la autenticidad y vigencia de la credencial.',
}


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_limited(response):
    data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('El artefacto excede el límite.')
    return data


def fetch_report(repo, run_id):
    base = f"https://api.github.com/repos/{repo}/actions"
    headers = {
        'Authorization': f"Bearer {os.environ['GH_TOKEN']}",
        'Accept': 'application/vnd.github+json',
    }
    with urlopen(Request(f'{base}/runs/{run_id}/artifacts', headers=headers), timeout=20) as response:
        artifacts = json.loads(read_limited(response))['artifacts']
    artifact = next((item for item in artifacts if item['name'] == 'security-report' and not item['expired']), None)
    if artifact is None:
        return None
    artifact_id = int(artifact['id'])
    request = Request(f'{base}/artifacts/{artifact_id}/zip', headers=headers)
    try:
        with build_opener(RejectRedirects()).open(request, timeout=20) as response:
            archive = read_limited(response)
    except HTTPError as error:
        location = error.headers.get('Location', '')
        if error.code not in {301, 302, 303, 307, 308} or urlsplit(location).scheme != 'https':
            raise
        # La URL de descarga está firmada. La credencial de GitHub queda en su API.
        with urlopen(location, timeout=20) as response:
            archive = read_limited(response)
    with ZipFile(io.BytesIO(archive)) as zipped:
        entry = zipped.getinfo('analysis.json')
        if entry.file_size > MAX_BYTES:
            raise ValueError('El reporte excede el límite.')
        with zipped.open(entry) as stream:
            return json.loads(read_limited(stream))


def summarize(report, repo, run_id):
    if not isinstance(report, dict) or report.get('result') != 'blocked':
        return None
    threshold = 0.80
    alerts = []
    for finding in report.get('findings', []):
        if finding.get('blocking') is not True:
            continue
        tags = {
            item['id'] for item in finding.get('categories', [])
            if item.get('id') in RECOMMENDATIONS
            and isinstance(item.get('score'), (int, float)) and item['score'] >= threshold
        }
        if not tags:
            continue
        path = re.sub(r'[^a-zA-Z0-9._/-]', '?', str(finding.get('path', '')))[:140]
        line = finding.get('location', {}).get('start_line')
        line = line if isinstance(line, int) and 1 <= line <= 1_000_000 else '?'
        alerts.append((path, line, sorted(tags)))
    if not alerts:
        return None
    lines = [f'Integración bloqueada en {repo}.', f'Hallazgos bloqueantes: {len(alerts)}.']
    for path, line, tags in alerts[:4]:
        lines.append(f'{path}:{line} · {", ".join(tags)}')
        lines.extend(RECOMMENDATIONS[tag] for tag in tags)
    lines.append(f'https://github.com/{repo}/actions/runs/{run_id}')
    return '\n'.join(lines)


def main():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text(encoding='utf-8'))
    run_id = int(event['workflow_run']['id'])
    repo = os.environ['GITHUB_REPOSITORY']
    report = fetch_report(repo, run_id)
    message = summarize(report, repo, run_id)
    if message is None:
        print('La ejecución no produjo un reporte con hallazgos bloqueantes.')
        return
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    chat_id = os.environ.get('TELEGRAM_CHAT_ID')
    if not token or not chat_id:
        print('::warning::Configura TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID para activar el envío.')
        return
    request = Request(
        f'https://api.telegram.org/bot{token}/sendMessage',
        data=json.dumps({'chat_id': chat_id, 'text': message}).encode(),
        headers={'Content-Type': 'application/json'},
    )
    with urlopen(request, timeout=15) as response:
        if not json.loads(read_limited(response)).get('ok'):
            raise ValueError('Telegram rechazó el mensaje.')
    print('Notificación enviada.')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Evita mostrar URLs de Telegram que contienen el token.
        raise SystemExit(f'Falló el envío o la lectura del reporte ({type(error).__name__}).') from None
