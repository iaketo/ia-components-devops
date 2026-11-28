"""Capture the real Grafana dashboard and Prometheus targets in the CI runner."""
import argparse
import json
import time
from pathlib import Path
from urllib.request import urlopen


def get(url):
    with urlopen(url, timeout=10) as response:
        return json.load(response)


def capture(uid, output):
    from playwright.sync_api import sync_playwright
    output.mkdir(parents=True, exist_ok=True)
    grafana = 'http://127.0.0.1:3000'
    prometheus = 'http://127.0.0.1:9090'
    dashboard = get(f'{grafana}/api/dashboards/uid/{uid}')['dashboard']
    targets = get(f'{prometheus}/api/v1/targets')['data']['activeTargets']
    # Only publish low-cardinality labels and health; no endpoint credentials or raw logs.
    (output / 'prometheus-targets.json').write_text(json.dumps([
        {'job': t.get('labels', {}).get('job'), 'health': t.get('health')}
        for t in targets], indent=2) + '\n', encoding='utf-8')
    panels = [p for p in dashboard.get('panels', []) if p.get('title') and p.get('type') != 'row']
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1920, 'height': 1200}, device_scale_factor=1)
        # Fixed time range for all screenshots of this run.
        now = int(time.time() * 1000)
        page.goto(f'{grafana}/d/{uid}?from={now-900000}&to={now}&kiosk', wait_until='domcontentloaded', timeout=60000)
        if not panels:
            raise RuntimeError('No dashboard panels found')
        page.get_by_text(panels[0]['title'], exact=True).first.wait_for(timeout=60000)
        page.wait_for_timeout(5000)
        page.screenshot(path=str(output / 'grafana-dashboard.png'), animations='disabled')
        # Capture visible sections, including logs, without inventing metric values.
        groups = [('grafana-recursos.png', ('cpu', 'memoria', 'memory')),
                  ('grafana-errores.png', ('error', 'latencia', 'p95')),
                  ('grafana-logs.png', ('logs', 'registros'))]
        for filename, keywords in groups:
            panel = next((x for x in panels if any(k in x['title'].lower() for k in keywords)), None)
            if panel is None:
                continue
            locator = page.get_by_text(panel['title'], exact=True).first
            locator.scroll_into_view_if_needed(timeout=15000)
            page.wait_for_timeout(2500)
            page.screenshot(path=str(output / filename), animations='disabled')
        page.goto(f'{prometheus}/targets', wait_until='domcontentloaded', timeout=60000)
        # Verify that the page shows a real configured scrape job before capturing.
        page.get_by_text('gmcomponents', exact=False).first.wait_for(timeout=45000)
        page.wait_for_timeout(1500)
        page.screenshot(path=str(output / 'prometheus-targets.png'), full_page=True, animations='disabled')
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uid', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture(args.uid, args.output)
