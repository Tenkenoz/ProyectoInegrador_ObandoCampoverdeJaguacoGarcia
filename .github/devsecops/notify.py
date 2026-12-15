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
    'A02:2025': 'Restringe los ajustes de depuración, permisos y exposición en producción.',
    'A03:2025': 'Revisa y actualiza dependencias obsoletas o no mantenidas y fija versiones verificadas.',
    'A04:2025': 'Usa primitivas criptográficas apropiadas para la finalidad y revisa su configuración.',
    'A05:2025': 'Separa los datos de las instrucciones mediante parámetros o APIs que apliquen la codificación adecuada.',
    'A06:2025': 'Aplica la lógica de negocio y los controles de seguridad en el servidor, no en el cliente.',
    'A07:2025': 'Verifica la credencial o la sesión antes de ejecutar la operación protegida.',
    'A08:2025': 'Verifica la procedencia e integridad de los datos antes de procesarlos.',
    'A09:2025': 'Registra eventos de seguridad sin credenciales ni datos sensibles y configura alertas oportunas.',
    'A10:2025': 'Captura errores específicos y conserva los controles de seguridad al manejar excepciones.',
    'API1:2023': 'Verifica el permiso del usuario sobre cada objeto solicitado.',
    'API2:2023': 'Valida la autenticidad y vigencia de la credencial antes de procesar la solicitud.',
    'API3:2023': 'Limita los campos que el cliente puede leer o modificar mediante DTOs y listas permitidas.',
    'API4:2023': 'Aplica límites de tamaño, paginación o cuotas antes de asignar recursos.',
    'API5:2023': 'Verifica el rol y la autorización por función en cada endpoint privilegiado.',
    'API6:2023': 'Aplica límites de frecuencia, idempotencia y controles de negocio en flujos sensibles.',
    'API7:2023': 'Valida la URL destino y restringe las peticiones salientes a destinos permitidos.',
    'API8:2023': 'Restringe la configuración de la API al mínimo necesario para el despliegue.',
    'API9:2023': 'Inventaría y documenta versiones y endpoints; retira rutas obsoletas o internas expuestas.',
    'API10:2023': 'Valida y limita los datos de servicios de terceros, usa TLS verificado y timeouts.',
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


def fetch_run(repo, run_id):
    url = f'https://api.github.com/repos/{repo}/actions/runs/{run_id}'
    headers = {
        'Authorization': f"Bearer {os.environ['GH_TOKEN']}",
        'Accept': 'application/vnd.github+json',
    }
    with urlopen(Request(url, headers=headers), timeout=20) as response:
        return json.loads(read_limited(response))


def pull_request_context(event, repo, run_id):
    run = event.get('workflow_run', {})
    pull_requests = run.get('pull_requests') or []
    if not pull_requests:
        try:
            run = {**run, **fetch_run(repo, run_id)}
        except Exception:
            pass
        pull_requests = run.get('pull_requests') or []
    pull_request = pull_requests[0] if pull_requests and isinstance(pull_requests[0], dict) else {}
    head = pull_request.get('head') if isinstance(pull_request.get('head'), dict) else {}
    base = pull_request.get('base') if isinstance(pull_request.get('base'), dict) else {}
    actor = run.get('actor') if isinstance(run.get('actor'), dict) else {}
    sender = event.get('sender') if isinstance(event.get('sender'), dict) else {}
    return {
        'pr_number': pull_request.get('number', '?'),
        'source_branch': head.get('ref') or run.get('head_branch') or '?',
        'target_branch': base.get('ref') or '?',
        'developer': actor.get('login') or sender.get('login') or '?',
        'head_sha': run.get('head_sha') or head.get('sha') or '',
    }


def safe_text(value, limit=160):
    text = re.sub(r'[\r\n]+', ' ', str(value or '')).strip()
    return text[:limit] or '?'


def summarize(report, repo, run_id, event=None):
    if not isinstance(report, dict) or report.get('result') != 'blocked':
        return None
    threshold = 0.80
    alerts = []
    findings = report.get('findings') if isinstance(report.get('findings'), list) else []
    for finding in findings:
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
        severity = safe_text(finding.get('severity') or 'no determinada', 40)
        service = safe_text(finding.get('service') or '.', 80)
        alerts.append((path, line, sorted(tags), severity, service))
    if not alerts:
        return None
    context = pull_request_context(event or {}, repo, run_id)
    services = sorted({service for _, _, _, _, service in alerts if service and service != '.'})
    if not services:
        services = ['.']
    commit = report.get('commit') or context['head_sha']
    short_commit = str(commit)[:7] if commit else '?'
    blocking_count = report.get('blocking_count')
    if not isinstance(blocking_count, int) or blocking_count < 0:
        blocking_count = len(alerts)
    total = blocking_count if len(findings) == 0 else len(findings)
    lines = [
        '==================================================',
        '⚠️ ALERTA DE SEGURIDAD: MERGE BLOQUEADO',
        '==================================================',
        '',
        f'Repositorio    : {repo}',
        f'Desarrollador  : {context["developer"]}',
        f'Pull Request   : #{context["pr_number"]}',
        f'Commit         : {short_commit}',
        f'Integración    : {context["source_branch"]} -> {context["target_branch"]}',
        f'Microservicios : {", ".join(services)}',
        '',
        '--------------------------------------------------',
        ' RESULTADOS DEL ANÁLISIS',
        '--------------------------------------------------',
    ]
    for index, (path, line, tags, severity, _) in enumerate(alerts[:4], 1):
        lines.append(f'{index}. {", ".join(tags)}')
        lines.append(f'   Ubicación : {path}:{line}')
        lines.append(f'   Severidad : {severity}')
        lines.append('   Mitigación:')
        lines.extend(f'   - {RECOMMENDATIONS[tag]}' for tag in tags)
        lines.append('')
    if len(alerts) > 4:
        lines.append(f'... y {len(alerts) - 4} hallazgo(s) bloqueante(s) adicional(es).')
        lines.append('')
    lines.extend([
        '--------------------------------------------------',
        ' RESULTADO GENERAL',
        '--------------------------------------------------',
        f'Total de vulnerabilidades detectadas : {total}',
        f'Hallazgos bloqueantes                 : {blocking_count}',
        'Estado                                : Integración rechazada / merge bloqueado',
        '',
        '--------------------------------------------------',
        f'Reporte: https://github.com/{repo}/actions/runs/{run_id}',
        '--------------------------------------------------',
    ])
    return '\n'.join(lines)[:4000]


def main():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text(encoding='utf-8'))
    run_id = int(event['workflow_run']['id'])
    repo = os.environ['GITHUB_REPOSITORY']
    report = fetch_report(repo, run_id)
    message = summarize(report, repo, run_id, event)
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
