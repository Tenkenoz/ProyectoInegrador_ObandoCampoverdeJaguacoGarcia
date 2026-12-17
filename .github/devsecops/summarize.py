"""Show scanner findings in GitHub Actions logs and the run summary."""

import json
import os
import re
import sys
from pathlib import PurePosixPath


def clean(value, limit=240):
    return re.sub(r'[\r\n\x00-\x1f|`]', ' ', str(value or '?')).strip()[:limit] or '?'


def safe_location(finding):
    path = str(finding.get('path') or '')
    parsed = PurePosixPath(path)
    if parsed.is_absolute() or '..' in parsed.parts or not re.fullmatch(r'[A-Za-z0-9_./-]+', path):
        path = '?'
    location = finding.get('location') if isinstance(finding.get('location'), dict) else {}
    line = location.get('start_line')
    end_line = location.get('end_line')
    if not isinstance(line, int) or not 1 <= line <= 1_000_000:
        line = None
    if not isinstance(end_line, int) or not isinstance(line, int) or not line <= end_line <= 1_000_000:
        end_line = line
    return path, line, end_line


def annotation_escape(value):
    return str(value).replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A').replace(':', '%3A').replace(',', '%2C')


def summarize(report):
    result = clean(report.get('result'), 40)
    findings = report.get('findings') if isinstance(report.get('findings'), list) else []
    blocking = [finding for finding in findings if isinstance(finding, dict) and finding.get('blocking') is True]
    lines = [
        '## Resultado del análisis de seguridad',
        '',
        f'**Estado:** `{result}`  ',
        f'**Archivos analizados:** {report.get("files_analyzed", "?")} · **Hallazgos:** {len(findings)} · **Bloqueantes:** {report.get("blocking_count", len(blocking))}',
    ]

    if report.get('result') == 'error':
        lines.extend(['', f'**Tipo de error del escáner:** `{clean(report.get("error") or "Error de análisis")}`'])
        for skipped in report.get('skipped', [])[:5]:
            if isinstance(skipped, dict):
                lines.append(f'- Ubicación: `{clean(skipped.get("path"))}` · Motivo: {clean(skipped.get("reason"))}')

    if blocking:
        lines.extend(['', '### Hallazgos que bloquean el merge', ''])
        lines.append('| Tipo de vulnerabilidad | Severidad | Ubicación |')
        lines.append('| --- | --- | --- |')
        for finding in blocking[:20]:
            path, line, end_line = safe_location(finding)
            categories = finding.get('categories') if isinstance(finding.get('categories'), list) else []
            kinds = ', '.join(
                f'{clean(item.get("id"), 32)} — {clean(item.get("name") or item.get("id"), 100)}'
                for item in categories if isinstance(item, dict)
            ) or clean(finding.get('artifact_type') or 'Riesgo de seguridad')
            severity = clean(finding.get('severity') or 'no determinada', 40)
            location = f'{path}:{line}' if line else path
            lines.append(f'| {kinds} | {severity} | `{location}` |')
            if path != '?':
                title = annotation_escape(clean(kinds, 120))
                message = annotation_escape(f'{severity}: {location}. {clean(finding.get("description"), 400)}')
                range_text = f',endLine={end_line}' if end_line and end_line != line else ''
                annotation_path = annotation_escape(f'project/{path}')
                print(f'::error file={annotation_path},line={line or 1}{range_text},title={title}::{message}')
            recommendations = finding.get('recommendations') if isinstance(finding.get('recommendations'), list) else []
            for recommendation in recommendations[:2]:
                lines.append(f'  - Recomendación: {clean(recommendation)}')
        if len(blocking) > 20:
            lines.append(f'\nSe omitieron {len(blocking) - 20} hallazgos adicionales del resumen.')
    elif report.get('result') == 'passed':
        lines.extend(['', 'No se detectaron hallazgos bloqueantes.'])

    return '\n'.join(lines)


def main():
    if len(sys.argv) != 2 or not os.path.isfile(sys.argv[1]):
        message = '## Resultado del análisis de seguridad\n\nNo se generó `analysis.json`; revisa los logs del paso de escaneo.'
    else:
        try:
            with open(sys.argv[1], encoding='utf-8') as report_file:
                report = json.load(report_file)
            if not isinstance(report, dict):
                raise ValueError('El reporte no es un objeto JSON.')
            message = summarize(report)
        except Exception as error:
            message = f'## Resultado del análisis de seguridad\n\nNo se pudo leer el reporte ({clean(type(error).__name__)}).'
    print(message)
    summary_path = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary_path:
        with open(summary_path, 'a', encoding='utf-8') as summary_file:
            summary_file.write(message + '\n')


if __name__ == '__main__':
    main()
