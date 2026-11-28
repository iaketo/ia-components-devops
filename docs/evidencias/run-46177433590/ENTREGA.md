# Índice de evidencias EV3 — GM Components

**Revisión técnica:** `ce9ab897dd17ee2e576d99c3b1437c03b99e327b` · [CI/CD #61](https://github.com/iaketo/ia-components-devops/actions/runs/46177433590).

| Indicador | Evidencias principales |
|---|---|
| IE1 — Monitoreo y logs | [Capturas reales de Grafana, Prometheus y Loki](azure/CAPTURAS.md); [Kubernetes CI: alertas, logs y recuperación](03-Kubernetes-graficos-logs-y-alertas/EVIDENCIA.md) |
| IE2 — Orquestación cloud | [Despliegue Azure y registro de pods](azure/README.md); [Kubernetes CI](03-Kubernetes-graficos-logs-y-alertas/EVIDENCIA.md) |
| IE3 — Dashboards | [Dashboard y métricas de Azure](azure/CAPTURAS.md); [Métricas de Compose CI](02-Graficos-y-metricas-locales/EVIDENCIA.md) |
| IE4 — Documentación | [Documentación técnica del proyecto](../../evaluacion_3_observabilidad.md); [resumen de la ejecución](README.md). Revisar que la documentación distinga los jobs actuales y ambos entornos. Las justificaciones y reflexiones corresponden al equipo. |
| IE5 — Cumplimiento | [Pruebas y seguridad CI](01-Pruebas-y-seguridad/EVIDENCIA.md); [pipeline aprobado y resultados de SonarQube](pipeline/README.md) |
| IE6 — Bloqueo | [Fallo real de SonarQube en PR #24, causa y corrección](pipeline/README.md) |

## Alcance de la evidencia

La ejecución #61 aprobó nueve jobs, incluido Release; el job 10 fue omitido por configuración. El despliegue Azure se inició manualmente con el script automatizado y se verificó la misma imagen por digest. Las capturas de Azure son manuales y las pruebas de caída controlada pertenecen al entorno temporal CI. Los informes CI originales y los artefactos se pueden consultar en la ejecución enlazada.
