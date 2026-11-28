"""Collect native CI screenshots and render independently verified API evidence."""
import argparse
from datetime import datetime, timezone
from html import escape
import json
import os
from pathlib import Path
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

GRAFANA = 'http://127.0.0.1:3000'
PROMETHEUS = 'http://127.0.0.1:9090'
GROUPS = (
    ('grafana-recursos.png', ('cpu', 'memoria', 'memory')),
    ('grafana-errores.png', ('error', 'latencia', 'p95')),
    ('grafana-logs.png', ('logs', 'registros')),
)
METRICS = (
    ('Gateway (1 = disponible)', 'probe_success{job="gateway-health"}'),
    ('Réplicas disponibles', 'sum(up{job="gmcomponents"})'),
    ('Cobertura CI (%)', 'gm_ci_test_coverage_percent'),
    ('Despliegue (s)', 'gm_ci_deployment_duration_seconds'),
    ('CPU por proceso (núcleos)', 'rate(process_cpu_seconds_total{job="gmcomponents"}[1m])'),
    ('Memoria por proceso (MiB)', 'process_resident_memory_bytes{job="gmcomponents"}/1048576'),
    ('Ejecuciones correctas', 'sum(gm_agent_runs_total{status="success"})'),
    ('Ejecuciones fallidas', 'sum(gm_agent_runs_total{status="error"})'),
    ('Tasa de errores (%)', '100*sum(gm_agent_runs_total{status="error"})/sum(gm_agent_runs_total)'),
    ('Latencia P95 (s)', 'histogram_quantile(0.95,sum by(le)(rate(gm_agent_duration_seconds_bucket[5m])))'),
)
CSS = '''*{box-sizing:border-box}body{background:#101820;color:#e5edf5;font:20px Arial,sans-serif;margin:0;padding:38px}h1{font-size:40px;margin:0 0 16px}h2{font-size:24px;color:#9ed4ed;margin:0 0 15px}.sub{color:#b9c8d5;font-size:19px;line-height:1.5;margin:0 0 24px;overflow-wrap:anywhere}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.card{border:1px solid #435360;border-radius:10px;background:#1b2733;padding:20px;min-height:135px;overflow-wrap:anywhere}.value{font-size:28px;color:#d0f0dd;margin:5px 0}.query{font:15px monospace;color:#a8bacb;margin-top:14px;overflow-wrap:anywhere}.foot{margin-top:24px;font-size:17px;color:#a8bacb}table{width:100%;border-collapse:collapse;background:#1b2733}td,th{padding:15px;text-align:left;border-bottom:1px solid #435360;overflow-wrap:anywhere}th{color:#9ed4ed}'''


def get(url):
    with urlopen(url, timeout=15) as response:
        return json.load(response)


def save_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def dashboard_url(uid, payload, now):
    path = urlsplit(payload.get('meta', {}).get('url', '')).path
    if not (path == f'/d/{uid}' or path.startswith(f'/d/{uid}/')):
        path = f'/d/{uid}'
    params = urlencode({'orgId': 1, 'from': now - 900000, 'to': now})
    return f'{GRAFANA}{path}?{params}'


def query_metric(label, expression, timestamp):
    params = urlencode({'query': expression, 'time': timestamp})
    payload = get(f'{PROMETHEUS}/api/v1/query?{params}')
    if payload.get('status') != 'success' or payload['data']['resultType'] != 'vector':
        raise RuntimeError(f'Invalid Prometheus result: {label}')
    samples = [{'instance': row.get('metric', {}).get('instance', ''),
                'value': row['value'][1], 'timestamp': row['value'][0]}
               for row in payload['data']['result']]
    return {'title': label, 'query': expression, 'samples': samples}


def read_targets():
    payload = get(f'{PROMETHEUS}/api/v1/targets')
    if payload.get('status') != 'success':
        raise RuntimeError('Invalid Prometheus targets response')
    targets = [{'job': t.get('labels', {}).get('job'),
                'instance': t.get('labels', {}).get('instance'),
                'health': t.get('health')}
               for t in payload['data']['activeTargets']]
    if not targets:
        raise RuntimeError('No active Prometheus targets')
    return targets


def metric_card(metric):
    samples = metric['samples']
    values = [f'<div class="value">{escape(str(s["value"]))} {escape(s["instance"])}</div>'
              for s in samples]
    content = ''.join(values) or '<div class="value">Sin muestras</div>'
    return (f'<article class="card"><h2>{escape(metric["title"])}</h2>{content}'
            f'<div class="query">{escape(metric["query"])}</div></article>')


def targets_table(targets):
    rows = ['<tr>' + ''.join(f'<td>{escape(str(t.get(k)))}</td>'
                             for k in ('job', 'instance', 'health')) + '</tr>' for t in targets]
    return '<table><thead><tr><th>Job</th><th>Instancia</th><th>Health</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table>'


def report_html(title, body, metadata):
    sub = (f'Entorno temporal CI | Dashboard: {metadata["uid"]} | UTC: {metadata["utc"]}\n'
           f'Commit: {metadata["commit"]} | Run: {metadata["run"]}')
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body><h1>{escape(title)}</h1><div class="sub">{escape(sub).replace(chr(10), "<br>")}</div>'
            f'{body}<div class="foot">Informe visual generado desde la API real de Prometheus. '
            'No es una captura de la interfaz de Grafana. La carga de CI puede ser sintética. '
            'Los valores ausentes no se sustituyen por ceros.</div></body></html>')


def render_report(page, path, title, body, metadata):
    page.set_content(report_html(title, body, metadata), wait_until='load')
    page.screenshot(path=str(path), full_page=True, animations='disabled')
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f'Failed to generate {path.name}')
    print(f'Captured API report: {path.name}', flush=True)


def capture_api(browser, uid, output, targets):
    timestamp = int(time.time())
    metadata = {'uid': uid, 'utc': datetime.fromtimestamp(timestamp, timezone.utc).isoformat(),
                'commit': os.environ.get('GITHUB_SHA', 'local'), 'run': os.environ.get('GITHUB_RUN_ID', 'local')}
    metrics = [query_metric(label, expression, timestamp) for label, expression in METRICS]
    if any(not metric['samples'] for metric in metrics[:4]):
        raise RuntimeError('Missing required gateway, replicas, coverage or deployment metrics')
    save_json(output / 'ci-visual-api.json', {'metadata': metadata, 'metrics': metrics, 'targets': targets})
    page = browser.new_page(viewport={'width': 1600, 'height': 1000}, java_script_enabled=False)
    try:
        cards = '<div class="grid">' + ''.join(metric_card(m) for m in metrics) + '</div>'
        render_report(page, output / 'ci-metricas-api.png', 'GM Components | Métricas CI', cards, metadata)
        render_report(page, output / 'ci-targets-api.png', 'GM Components | Targets CI', targets_table(targets), metadata)
    finally:
        page.close()


def panel_locator(page, title):
    header = page.get_by_test_id(f'data-testid Panel header {title}')
    region = page.get_by_label(f'{title} panel', exact=True)
    text = page.get_by_text(title, exact=True)
    return header.or_(region).or_(text).filter(visible=True).first


def open_page(page, url):
    response = page.goto(url, wait_until='domcontentloaded', timeout=30000)
    if response is None or not response.ok:
        raise RuntimeError(f'HTTP navigation failed: {url}')
    print(f'Browser URL: {page.url}; HTTP {response.status}', flush=True)


def capture_panel(page, panel, destination):
    locator = panel_locator(page, panel['title'])
    locator.wait_for(timeout=15000)
    locator.scroll_into_view_if_needed(timeout=10000)
    page.wait_for_timeout(2000)
    page.screenshot(path=str(destination), animations='disabled')
    print(f'Captured native {destination.name}: {panel["title"]}', flush=True)


def capture_grafana(page, uid, payload, output):
    panels = [p for p in payload['dashboard'].get('panels', [])
              if p.get('title') and p.get('type') != 'row']
    if not panels:
        raise RuntimeError('No dashboard panels found')
    open_page(page, dashboard_url(uid, payload, int(time.time() * 1000)))
    capture_panel(page, panels[0], output / 'grafana-dashboard.png')
    for filename, keywords in GROUPS:
        panel = next((p for p in panels if any(k in p['title'].lower() for k in keywords)), None)
        if panel is not None:
            capture_panel(page, panel, output / filename)


def capture_targets(page, output):
    open_page(page, f'{PROMETHEUS}/targets')
    page.get_by_text('gmcomponents', exact=False).filter(visible=True).first.wait_for(timeout=15000)
    page.screenshot(path=str(output / 'prometheus-targets.png'), full_page=True, animations='disabled')
    print('Captured native prometheus-targets.png', flush=True)


def capture_native(browser, label, action):
    page = browser.new_page(viewport={'width': 1920, 'height': 1200}, device_scale_factor=1)
    diagnostics = []
    page.on('pageerror', lambda error: diagnostics.append(str(error)[:400]))
    page.on('requestfailed', lambda req: diagnostics.append(f'{req.failure}: {urlsplit(req.url).path}'[:400]))
    try:
        action(page)
        return {'status': 'captured', 'browser_diagnostics': diagnostics[:20]}
    except Exception as error:
        # API reports are already generated and validated. The native UI is supplementary.
        print(f'::warning::{label} native UI unavailable; API report retained', flush=True)
        return {'status': 'unavailable', 'reason': str(error)[:1000], 'url': page.url,
                'title': page.title(), 'browser_diagnostics': diagnostics[:20]}
    finally:
        page.close()


def capture(uid, output):
    from playwright.sync_api import sync_playwright
    output.mkdir(parents=True, exist_ok=True)
    payload = get(f'{GRAFANA}/api/dashboards/uid/{uid}')
    if payload['dashboard']['uid'] != uid:
        raise RuntimeError('Unexpected Grafana dashboard UID')
    targets = read_targets()
    save_json(output / 'prometheus-targets.json', targets)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            capture_api(browser, uid, output, targets)
            results = {'prometheus': capture_native(browser, 'Prometheus', lambda page: capture_targets(page, output)),
                       'grafana': capture_native(browser, 'Grafana', lambda page: capture_grafana(page, uid, payload, output))}
            save_json(output / 'capture-diagnostics.json', results)
        finally:
            browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uid', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture(args.uid, args.output)
