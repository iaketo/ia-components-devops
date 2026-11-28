"""Build a safe Markdown summary from actual reports, without copying raw logs."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter


def load(path):
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def fmt(value):
    if value is None:
        return 'No disponible'
    if isinstance(value, bool):
        return 'Sí' if value else 'No'
    if isinstance(value, list):
        return ', '.join(fmt(x) for x in value) or 'Sin datos'
    if isinstance(value, float):
        return f'{value:.2f}'
    return str(value).replace('|', r'\|').replace('\n', ' ')


def coverage_rows(output, add):
    coverage = output / 'coverage.xml'
    if coverage.is_file():
        try:
            add('Cobertura (%)', float(ET.parse(coverage).getroot().attrib['line-rate']) * 100)
        except (OSError, ValueError, KeyError, ET.ParseError):
            add('Cobertura (%)', None)


def test_rows(output, add):
    tests = output / 'tests.xml'
    if tests.is_file():
        try:
            cases = list(ET.parse(tests).iter('testcase'))
            for label, tag in [('Fallos', 'failure'), ('Errores', 'error'), ('Omitidas', 'skipped')]:
                add(label, sum(case.find(tag) is not None for case in cases))
            add('Casos de prueba', len(cases))
        except (OSError, ET.ParseError):
            add('Casos de prueba', None)


def audit_rows(output, add):
    audit = load(output / 'dependency-audit.json')
    if isinstance(audit, dict) and isinstance(audit.get('dependencies'), list):
        deps = audit['dependencies']
        add('Dependencias en auditoría', len(deps))
        add('Dependencias omitidas', sum(bool(d.get('skip_reason')) for d in deps))
        add('Vulnerabilidades registradas', sum(len(d.get('vulns', [])) for d in deps))


def quality_rows(output, add):
    sonar = load(output / 'sonarqube.json')
    if sonar:
        add('SonarQube Quality Gate', sonar.get('projectStatus', {}).get('status'))
    compliance = load(output / 'compliance.json')
    if compliance:
        add('Cumplimiento aprobado', compliance.get('passed'))
        for key, value in sorted(compliance.get('checks', {}).items()):
            add(key, value)


def monitoring_rows(output, add):
    mon = load(output / 'monitoring.json')
    for key, label in [('replicas_up', 'Réplicas UP (1 = disponible)'), ('gateway_probe_success', 'Sonda HTTP'), ('coverage_percent', 'Cobertura CI (%)'), ('deployment_seconds', 'Duración de despliegue (s)')]:
        if key in mon:
            add(label, mon[key])


def runtime_rows(output, add):
    runtime = load(output / 'runtime-verification.json')
    if runtime:
        add('Verificación de Kubernetes aprobada', runtime.get('passed'))
        add('Carga sintética de CI', runtime.get('synthetic_load'))
        for key in ('successes', 'errors', 'observations', 'cpu_processes', 'memory_processes'):
            if key in runtime.get('telemetry', {}):
                add(key, runtime['telemetry'][key])
        logs = runtime.get('centralized_logs', {})
        add('Pods con logs correlacionados', len(logs))
        add('Registros correlacionados comprobados', sum(len(records) for records in logs.values()))
        add('Detección de caída / alerta (s)', runtime.get('outage', {}).get('detected_seconds'))
        add('Gateway recuperado', runtime.get('outage', {}).get('recovered'))
        add('Reposición de pod (s)', runtime.get('self_healing', {}).get('recovered_seconds'))
        add('Pods listos tras reposición', len(runtime.get('self_healing', {}).get('ready_pods', [])))


def resource_rows(output, add):
    resources = load(output / 'resources.json')
    if resources:
        pods = [x for x in resources.get('items', []) if x.get('kind') == 'Pod']
        add('Pods observados', len(pods))
        add('Pods Running', sum(p.get('status', {}).get('phase') == 'Running' for p in pods))
        add('Pods Ready', sum(any(c.get('type') == 'Ready' and c.get('status') == 'True' for c in p.get('status', {}).get('conditions', [])) for p in pods))


def target_rows(output, add):
    targets = load(output / 'prometheus-targets.json')
    if isinstance(targets, list):
        counts = Counter((x.get('job'), x.get('health')) for x in targets)
        for (job, health), count in sorted(counts.items(), key=lambda x: str(x[0])):
            add(f'Target {job} ({health})', count)


def write_report(kind, output, revision):
    output = Path(output)
    rows = []

    def add(name, value):
        rows.append((name, value))

    for collect in (coverage_rows, test_rows, audit_rows, quality_rows,
                    monitoring_rows, runtime_rows, resource_rows, target_rows):
        collect(output, add)

    lines = [f'# Evidencia: {revision["package"]}', '', f'- Commit: `{revision["commit"]}`', f'- Rama: `{revision["branch"]}`', f'- [Ejecución original]({revision["run_url"]})', '',
             'Resultados observados en los archivos de esta ejecución. Los valores ausentes no se consideran aprobados.', '']
    if kind in ('compose', 'kubernetes'):
        lines += ['Entorno temporal de CI. Las pruebas de observabilidad pueden usar carga sintética identificada; no representan tráfico de usuarios de Azure.', '']
    if kind == 'blocking':
        lines += ['Demostración controlada con evidencia sintética; se espera el rechazo.', '']
    lines += ['| Comprobación | Resultado |', '|---|---|'] + [f'| {fmt(k)} | {fmt(v)} |' for k, v in rows]
    lines += ['', '## Evidencia visual de la ejecución', '', 'Los archivos ci-*-api.png son informes de consultas reales de Prometheus; no son capturas nativas de Grafana. Los demás PNG conservan su origen.', '']
    images = sorted(output.glob('*.png'))
    if not images:
        lines += ['No hay capturas disponibles en este paquete. Consultar la ejecución original.']
    for image in images:
        lines += [f'### {image.stem}', '', f'![{image.stem}]({image.name})', '']
    lines += ['', 'Los archivos técnicos originales permanecen en el artefacto de GitHub Actions.']
    (output / 'EVIDENCIA.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
