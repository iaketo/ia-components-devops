"""Capture the Grafana dashboard and Prometheus targets in the CI runner."""
import argparse
import json
import time
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

GRAFANA = 'http://127.0.0.1:3000'
PROMETHEUS = 'http://127.0.0.1:9090'
GROUPS = (
    ('grafana-recursos.png', ('cpu', 'memoria', 'memory')),
    ('grafana-errores.png', ('error', 'latencia', 'p95')),
    ('grafana-logs.png', ('logs', 'registros')),
)


def get(url):
    with urlopen(url, timeout=10) as response:
        return json.load(response)


def dashboard_url(uid, payload, now):
    # Use the canonical dashboard path returned by Grafana, not a guessed slug.
    path = urlsplit(payload.get('meta', {}).get('url', '')).path
    if not (path == f'/d/{uid}' or path.startswith(f'/d/{uid}/')):
        path = f'/d/{uid}'
    params = urlencode({'orgId': 1, 'from': now - 900000, 'to': now})
    return f'{GRAFANA}{path}?{params}'


def panel_locator(page, title):
    # Grafana 12 exposes a stable test ID on its panel container.
    header = page.get_by_test_id(f'data-testid Panel header {title}')
    region = page.get_by_label(f'{title} panel', exact=True)
    text = page.get_by_text(title, exact=True)
    return header.or_(region).or_(text).filter(visible=True).first


def open_page(page, url):
    response = page.goto(url, wait_until='domcontentloaded', timeout=60000)
    if response is None or not response.ok:
        raise RuntimeError(f'HTTP navigation failed: {url}')
    print(f'Browser URL: {page.url}; HTTP {response.status}', flush=True)


def capture_panel(page, panel, destination):
    locator = panel_locator(page, panel['title'])
    locator.wait_for(timeout=60000)
    locator.scroll_into_view_if_needed(timeout=15000)
    # Allow lazy-loaded data to render after scrolling.
    page.wait_for_timeout(3500)
    page.screenshot(path=str(destination), animations='disabled')
    print(f'Captured {destination.name}: {panel["title"]}', flush=True)


def capture_grafana(page, uid, payload, output):
    panels = [p for p in payload['dashboard'].get('panels', [])
              if p.get('title') and p.get('type') != 'row']
    if not panels:
        raise RuntimeError('No dashboard panels found')
    open_page(page, dashboard_url(uid, payload, int(time.time() * 1000)))
    capture_panel(page, panels[0], output / 'grafana-dashboard.png')
    for filename, keywords in GROUPS:
        panel = next((p for p in panels
                      if any(k in p['title'].lower() for k in keywords)), None)
        if panel is not None:
            capture_panel(page, panel, output / filename)


def capture_targets(page, output):
    open_page(page, f'{PROMETHEUS}/targets')
    page.get_by_text('gmcomponents', exact=False).filter(visible=True).first.wait_for(timeout=45000)
    page.wait_for_timeout(1500)
    page.screenshot(path=str(output / 'prometheus-targets.png'),
                    full_page=True, animations='disabled')
    print('Captured prometheus-targets.png', flush=True)


def capture_task(page, label, action):
    # Continue collecting independent evidence, but do not claim success on failure.
    try:
        action()
    except Exception as error:
        print(f'{label} failed: {error}', flush=True)
        print(f'Final URL: {page.url}; page title: {page.title()}', flush=True)
        print('Visible Grafana panel selectors:', page.locator(
            '[data-testid^="data-testid Panel header "]').count(), flush=True)
        return False
    return True


def capture(uid, output):
    from playwright.sync_api import sync_playwright
    output.mkdir(parents=True, exist_ok=True)
    payload = get(f'{GRAFANA}/api/dashboards/uid/{uid}')
    targets = get(f'{PROMETHEUS}/api/v1/targets')['data']['activeTargets']
    (output / 'prometheus-targets.json').write_text(json.dumps([
        {'job': t.get('labels', {}).get('job'), 'health': t.get('health')}
        for t in targets], indent=2) + '\n', encoding='utf-8')
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1920, 'height': 1200}, device_scale_factor=1)
        try:
            targets_ok = capture_task(page, 'Prometheus', lambda: capture_targets(page, output))
            grafana_ok = capture_task(page, 'Grafana', lambda: capture_grafana(page, uid, payload, output))
        finally:
            browser.close()
    if not (targets_ok and grafana_ok):
        raise RuntimeError('Incomplete visual evidence; see capture diagnostics')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uid', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture(args.uid, args.output)
