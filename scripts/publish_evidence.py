"""Prepare a reviewable public evidence snapshot from a successful main run."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from evidence_report import write_report

REPO = 'iaketo/ia-components-devops'
PACKAGES = {'01-Pruebas-y-seguridad': 'quality', '02-Graficos-y-metricas-locales': 'compose', '03-Kubernetes-graficos-logs-y-alertas': 'kubernetes'}
IMAGES = {'grafana-dashboard.png', 'grafana-recursos.png', 'grafana-errores.png', 'grafana-logs.png', 'prometheus-targets.png', 'ci-metricas-api.png', 'ci-targets-api.png'}

def gh(*args):
    return subprocess.check_output(['gh', *args, '--repo', REPO], text=True)

def main(run_id):
    run = json.loads(gh('run', 'view', run_id, '--json', 'conclusion,headBranch,headSha,event,url,jobs,workflowName'))
    if run['headBranch'] != 'main' or run['conclusion'] != 'success' or run['event'] not in ('push', 'workflow_dispatch') or run['workflowName'] != 'GM Components - CI/CD':
        raise RuntimeError('Se requiere una ejecución exitosa del CI habitual en main.')
    root = Path('docs/evidencias')
    destination = root / f'run-{run_id}'
    if destination.exists():
        raise RuntimeError('La carpeta de esa ejecución ya existe.')
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        stage = temp / 'public'
        stage.mkdir()
        sections = []
        for name, kind in PACKAGES.items():
            raw = temp / name
            gh('run', 'download', run_id, '--name', name, '--dir', str(raw))
            revision = json.loads((raw / 'REVISION.json').read_text(encoding='utf-8'))
            if revision['commit'] != run['headSha'] or revision['run_url'].rstrip('/') != run['url'].rstrip('/'):
                raise RuntimeError(f'Revision no coincide: {name}')
            write_report(kind, raw, revision)
            target = stage / name
            target.mkdir()
            shutil.copyfile(raw / 'EVIDENCIA.md', target / 'EVIDENCIA.md')
            for image in raw.glob('*.png'):
                if image.name in IMAGES:
                    shutil.copyfile(image, target / image.name)
            # Do not publish raw traces, logs, configuration or secrets.
            sections.append(f'- [{name}]({name}/EVIDENCIA.md)')
        lines = ['# Evidencia CI/CD', '', f'- [Ejecución {run_id}]({run["url"]})', f'- Commit: `{run["headSha"]}`', '- Entorno: CI (Docker Compose y Kubernetes kind temporal).', '', '| Job | Resultado |', '|---|---|']
        lines += [f'| {j["name"]} | {j.get("conclusion") or j.get("status")} |' for j in run['jobs']]
        lines += ['', '## Paquetes', '', *sections]
        (stage / 'README.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        shutil.copytree(stage, destination)
    index = root / 'README.md'
    with index.open('a', encoding='utf-8') as f:
        f.write(f'\n- [Ejecución CI {run_id} — informes y capturas](run-{run_id}/README.md)\n')
    print(f'Evidencias preparadas: {destination}. Revisar PNG y Markdown antes de publicar. No se hizo commit.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_id')
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9]+', args.run_id):
        parser.error('run_id debe ser numerico')
    main(args.run_id)
