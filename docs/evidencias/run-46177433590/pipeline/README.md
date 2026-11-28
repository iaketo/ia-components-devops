# Evidencias visuales del pipeline — IE5 e IE6

## Ejecución aprobada de main

[GitHub Actions #61](https://github.com/iaketo/ia-components-devops/actions/runs/46177433590): nueve jobs exitosos, job 10 omitido por configuración, ocho artefactos, duración total 18 min 54 s.

![Pipeline aprobado](pipeline-main-61.png)

## Bloqueo real por SonarQube

La ejecución #54 del [PR #24](https://github.com/iaketo/ia-components-devops/pull/24) rechazó el Quality Gate de SonarQube. La construcción, las pruebas de integración y Kubernetes quedaron omitidos. Se corrigió el defecto detectado antes de integrar el PR. Esta captura es de una ejecución anterior, no de la #61. Release y Deploy Azure tampoco se ejecutaron; ambos están restringidos a main y su omisión en un PR no demuestra por sí sola el bloqueo de producción.

![Pipeline bloqueado por SonarQube](pipeline-pr24-54.png)

## Causa documentada del rechazo #54

El reporte original registra una violación crítica (`python:S3776`): complejidad cognitiva 32 frente al máximo 15, en `scripts/evidence_report.py`, línea 29. Cero vulnerabilidades y cero violaciones bloqueantes.

- [Reporte original del Quality Gate rechazado](sonarqube-pr24-54.json)
- [Extracto de la incidencia crítica](sonarqube-incidencia-pr24-54.json)
