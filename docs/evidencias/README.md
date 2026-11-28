# Evidencias EV3 — GM Components

**[Entrega final por indicador (IE1–IE6)](run-46177433590/ENTREGA.md)**


Este índice separa implementación, evidencia de CI y evidencia del servidor Azure.
No se presentan resultados simulados como tráfico real de usuarios.

| Indicador | Evidencia y acceso |
|---|---|
| IE1 — Monitoreo (20%) | [Artefactos y ejecuciones CI](https://github.com/iaketo/ia-components-devops/actions/workflows/ci.yml); paquetes 02 y 03: Grafana, targets, logs correlacionados y alertas. |
| IE2 — Orquestación cloud (20%) | Paquete 03: kind efímero, pods y recuperación. [Demo Azure K3s](https://gmcomponents-1cca08c0d2.westus2.cloudapp.azure.com) (requiere credenciales entregadas por canal privado; depende de que la VM esté encendida). |
| IE3 — Dashboards (10%) | Paquetes 02 y 03: PNG y métricas CI; [diseño del dashboard](../diseno_dashboard.md). |
| IE4 — Documentación (10%) | [Procedimiento EV3](../evaluacion_3_observabilidad.md), [guía de monitoreo](../../monitoring/README.md). |
| IE5 — Cumplimiento (20%) | Paquetes 01 y 05: pruebas, cobertura, SonarQube y auditoría de dependencias de la imagen. |
| IE6 — Bloqueo (20%) | [Demostración controlada de seguridad](https://github.com/iaketo/ia-components-devops/actions/runs/45087556657), con datos sintéticos y la política del proyecto. [Fallo real y corrección](run-46177433590/pipeline/README.md). |

## Resultados publicados

Los informes y PNG revisados de ejecuciones exitosas se publican en subcarpetas `run-<ID>` mediante `scripts/publish_evidence.py`. Cada informe enlaza la ejecución original y conserva la revisión. La publicación es deliberadamente manual, después de revisar que no haya datos privados. Los artefactos originales permanecen en Actions. Las capturas de Azure se guardan por separado y deben identificarse por fecha y revisión desplegada.

## Ejecución de referencia anterior a las capturas automáticas

- [CI main 46158928095](https://github.com/iaketo/ia-components-devops/actions/runs/46158928095): nueve etapas aprobadas; despliegue automático de Azure aún omitido en esa ejecución.
- [Demostración de bloqueo 45087556657](https://github.com/iaketo/ia-components-devops/actions/runs/45087556657): fallo esperado y job dependiente omitido.

- [Ejecución CI 46177433590 — informes y capturas](run-46177433590/README.md)

- [Entrega EV3 - Evidencias por indicador](run-46177433590/ENTREGA.md)
