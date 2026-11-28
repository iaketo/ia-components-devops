# Evaluación Parcial 3: observabilidad y cumplimiento

## Acceso a los servicios y reportes

El [índice de servicios y paneles](../monitoring/README.md) reúne los accesos a Grafana, Prometheus, logs, alertas y Kubernetes, con instrucciones para Windows y ejecución manual en GitHub. Los paquetes nuevos están numerados y contienen `ABRIR-RESUMEN.html` para abrir las evidencias en el navegador, además de `REVISION.json` para identificar el commit y la ejecución. Los artefactos de ejecuciones antiguas conservan los prefijos `quality-`, `deployment-`, `kubernetes-` y `blocking-demo-`.

## Alcance y pauta

Base técnica verificada: `main`, commit `ce9ab897dd17ee2e576d99c3b1437c03b99e327b`, [ejecución #61](https://github.com/iaketo/ia-components-devops/actions/runs/46177433590). Se conserva el alcance funcional, cobertura mínima del 80%, auditoría, SonarQube y dos réplicas.

CI usa kind temporal. Azure ejecuta K3s con la imagen aprobada; es una VM de demostración, no un clúster de alta disponibilidad.

| Indicador | Peso | Implementación/evidencia |
|---|---:|---|
| IE1: monitoreo y logs | 20% | Prometheus por réplica, sonda HTTP, métricas del proceso y agente; Alloy recoge stdout de ambos pods y Loki centraliza logs correlacionados por `trace_id` |
| IE2: orquestación cloud | 20% | kind automatizado en CI; K3s en VM Azure con HTTPS, misma imagen por digest y monitoreo verificado |
| IE3: dashboard CI/CD | 10% | Grafana provisionado con cobertura, despliegue, CPU, memoria, errores, P95, logs y alertas; métricas CI provienen de cobertura y tiempos reales |
| IE4: documentación | 10% | Este procedimiento y el mapa operativo del pipeline, métricas y evidencias; las reflexiones personales corresponden al equipo |
| IE5: cumplimiento | 20% | Auditoría completa pip-audit, SonarQube, cobertura >=80%, gate que rechaza evidencia ausente/inválida y comprobaciones de contenedores Kubernetes restringidos |
| IE6: bloqueo | 20% | Gates bloqueantes; fallo real de SonarQube en PR #24; demostración sintética complementaria |

## Flujo CI/CD y trazabilidad

```mermaid
flowchart TD
    V[01 Validate] --> T[02 Tests and Coverage]
    T --> S[03 Security Audit]
    T --> Q[04 SonarQube]
    S --> G[05 Quality Gate]
    Q --> G
    T --> G
    G --> B[06 Build Docker]
    B --> I[07 Integration Tests and Agent]
    B --> K[08 Kubernetes and Observability]
    I --> R[09 Release GHCR]
    K --> R
    R -. Job 10 condicionado .-> D[10 Deploy Azure K3s]
    R --> M[Invocación manual verificada del script]
    M --> A[Azure K3s]
```

| Job | Responsabilidad y resultado esperado |
|---|---|
| 01 Validate | Valida configuración y reglas Prometheus con promtool y configuración Compose. |
| 02 Tests and Coverage | Pytest, JUnit, cobertura mínima del 80%, inventario exacto de dependencias y normalización del XML para SonarQube. |
| 03 Security Audit | pip-audit sobre el inventario de Tests; rechaza vulnerabilidades o auditoría incompleta. |
| 04 SonarQube | Servidor temporal, análisis de código y Quality Gate obligatorio. |
| 05 Quality Gate | `compliance_gate.py` exige los reportes reales, cobertura válida, auditoría completa y SonarQube OK. Si falla no se construye la imagen. |
| 06 Build Docker | Construye por SHA y audita las dependencias de la imagen AMD64. Exporta la imagen comprobada. |
| 07 Integration Tests and Agent | Carga la imagen, despliega dos réplicas Compose, verifica gateway y smoke tests; publica métricas CI en Pushgateway y consulta Prometheus/Grafana. |
| 08 Kubernetes and Observability | En un runner independiente crea kind, carga la misma imagen, verifica dos pods, métricas, logs, alerta y reposición de pod. El clúster se elimina al terminar. |
| 09 Release | Solo en main, después de integración y Kubernetes, publica la imagen aprobada en GHCR y obtiene su digest. |
| 10 Deploy Azure (K3s) | Etapa condicionada por configuración; no ejecutada en #61. El despliegue real se inició mediante el script con la imagen de Release. |

Security Audit y SonarQube se ejecutan en paralelo, al igual que Integration y Kubernetes. Build depende de Quality Gate. Si falla un control obligatorio, no se construye la imagen. En #61 no se encontraron PNG automáticos en los paquetes descargados; se conservan los informes y registros de CI.

`ci_metrics.py` toma la cobertura del XML y el tiempo medido del despliegue, sin incluir el build. Pushgateway publica estas métricas. `check_monitoring.py` comprueba las dos réplicas, el gateway, la cobertura y la duración. En kind, `check_kubernetes.py` prueba la caída del gateway, la alerta y el reemplazo de un pod.

En el PR #24 (#54), SonarQube rechazó la regla `python:S3776` (complejidad 32, máximo 15). Build e integración quedaron omitidos. Se refactorizó la función y el CI pasó sin cambiar los controles. [Informe del fallo](evidencias/run-46177433590/pipeline/README.md).

## Arquitectura tecnológica de Azure

```mermaid
flowchart TD
    U[Usuario HTTPS] --> C[Caddy TLS y autenticación]
    C --> N[Nginx Gateway]
    N --> A[GM Components réplica 1]
    N --> B[GM Components réplica 2]
    A --> X[Catálogo externo / Groq]
    B --> X
    A --> P[Prometheus: métricas por proceso]
    B --> P
    N --> BB[Blackbox Exporter]
    BB --> P
    PG[Pushgateway: métricas CI] --> P
    P --> AM[Alertmanager]
    A --> AL[Alloy: logs de pods]
    B --> AL
    AL --> L[Loki]
    P --> F[Grafana]
    L --> F
    subgraph Azure VM Ubuntu con K3s
        N
        A
        B
        P
        BB
        PG
        AM
        AL
        L
        F
    end
```

La VM Ubuntu de West US 2 ejecuta K3s de un nodo. Caddy recibe HTTPS y Nginx distribuye las peticiones entre las dos réplicas. Prometheus recoge métricas, Alloy envía logs a Loki y Grafana consulta ambas fuentes. Alertmanager recibe las alertas de Prometheus. Los servicios de monitoreo se consultan por túnel. Prometheus, Loki y Grafana usan PVC; no hay alta disponibilidad entre nodos ni sesiones compartidas.

El despliegue registró 10 pods Running, 94,67% de cobertura y 94 s de duración. [Registro de Azure](evidencias/run-46177433590/azure/README.md).

## Ejecutar y consultar

Requiere Docker Compose y las dependencias de desarrollo si se ejecutan scripts/tests en el host.

```bash
# Shell desde la raíz del repositorio; conserva la opción básica de EP2.
export COMPOSE_FILE=docker-compose.yml:docker-compose.monitoring.yml
export VCS_REF="$(git rev-parse HEAD)"
export APP_IMAGE="gmcomponents-ev2:$VCS_REF"
docker compose config --quiet
docker compose run --rm --no-deps --entrypoint promtool prometheus check config /etc/prometheus/prometheus.yml
docker compose build gmcomponents
DEPLOY_STARTED_AT=$(date +%s)
docker compose up -d --no-build --scale gmcomponents=2 --wait --wait-timeout 180
curl --fail http://127.0.0.1:8501/_stcore/health
docker compose exec -T --index 1 gmcomponents python scripts/smoke_test.py
docker compose exec -T --index 2 gmcomponents python scripts/smoke_test.py
# coverage.xml debe ser el reporte real de tests de esta revisión.
python scripts/ci_metrics.py --coverage coverage.xml --deployment-seconds "$(( $(date +%s) - DEPLOY_STARTED_AT ))"
curl --fail --data-binary @reports/ci-metrics.prom http://127.0.0.1:9091/metrics/job/gmcomponents-ci
python scripts/check_monitoring.py
```

- Aplicación y trazas: [Streamlit](http://127.0.0.1:8501), página Observabilidad.
- [Grafana EP3](http://127.0.0.1:3000/d/gmcomponents-ep3): provisionado automáticamente, acceso anónimo Viewer exclusivamente en loopback.
- [Prometheus](http://127.0.0.1:9090): consultar targets, series y alertas.
- [Pushgateway](http://127.0.0.1:9091): recibe evidencia de CI. No se publica fuera de loopback.

No cambiar esos bindings a interfaces públicas sin autenticación. El exporter interno 9100 no publica puerto en el host. Su arranque ocurre en `scripts/run_app.py`, antes de recibir sesiones Streamlit; cada proceso mantiene sus propias series. Las etiquetas solo contienen estados y `source=app|self_test`, de cardinalidad acotada; no IDs de trazas, consultas, respuestas o secretos.

Para registrar ejecuciones de la aplicación, analizar un carrito en Streamlit. Las métricas de errores/latencia necesitan ejecuciones y varias muestras; ausencia de datos no equivale a cero fallas. Los smoke tests corren en procesos aparte y no incrementan los contadores del proceso web. Para validar la cadena de observabilidad del propio proceso web, CI activa `OBSERVABILITY_SELF_TEST=true` únicamente en Kubernetes. Cada pod registra una ejecución sintética exitosa y otra fallida. Sus series llevan `source=self_test` y los logs `operation=observability_self_test`; los paneles operativos y la alerta de errores filtran `source=app`. La opción está desactivada por defecto y no añade endpoints de inyección de errores.

```bash
# Logs operativos correlacionados (event, trace_id, ok, duration_ms).
docker compose logs --no-color gmcomponents
# Detalle de trazas por réplica: contienen contexto y errores, tratar como datos privados.
docker compose exec -T --index 1 gmcomponents cat /data/observability_data/traces.jsonl
docker compose exec -T --index 2 gmcomponents cat /data/observability_data/traces.jsonl
# Limpieza del entorno local, elimina también el historial de monitoreo.
docker compose down --volumes --remove-orphans
```

Cada réplica conserva su propio volumen anónimo `/data`; el dashboard Streamlit muestra la réplica que atiende esa sesión. Prometheus agrega ambas y retiene siete días mientras se conserve su volumen. Grafana consulta Prometheus mediante una fuente de datos provisionada con UID estable.

## Métricas y lectura operativa

| Señal | Fuente real | Comprobación operativa sugerida |
|---|---|---|
| Disponibilidad | `probe_success` del health HTTP del gateway | Revisar gateway, salud y logs de réplicas si vale 0; no demuestra que Groq esté operativo |
| Exporters disponibles | `up{job="gmcomponents"}` por IP | Comprobar proceso exporter y red si falta una réplica |
| CPU | `rate(process_cpu_seconds_total[1m])` | Revisar carga del proceso Python; no equivale a CPU del nodo ni de todos los procesos del contenedor |
| Memoria | `process_resident_memory_bytes` | Comparar memoria del proceso con el límite de 2 GiB por réplica; revisar embeddings/cache |
| Errores | `gm_agent_runs_total{status="error"}` | Localizar `trace_id` en stdout y JSONL; no cuenta errores recuperados que no finalizan la ejecución como fallida |
| Latencia P95 | Histograma `gm_agent_duration_seconds` | Consultar pasos de la traza para localizar la operación lenta |
| Cobertura | `gm_ci_test_coverage_percent` desde XML | El gate exige >=80%; revisar reporte por módulo, no solo el total |
| Duración despliegue | `gm_ci_deployment_duration_seconds` | Comparar arranque/smoke con evidencia anterior; el tiempo de build se observa en Actions |

Las cinco pruebas de reglas (`monitoring/alerts.test.yml`) verifican espera de 30 s, desaparición de todos los targets, pérdida de una réplica, primer error real y exclusión de errores sintéticos. Los contadores publican cero desde el arranque para permitir detectar el primer incremento. Hay reglas para gateway caído 30 s, menos de dos exporters durante 30 s (también si desaparecen todos los targets) y errores del agente en cinco minutos. En Kubernetes Prometheus las entrega a Alertmanager y el ensayo de caída verifica esa recepción. El receptor es local, visible por API/UI; no envía correos ni mensajes a terceros.

## Demostrar el bloqueo sin comprometer el proyecto

```bash
python -m pytest tests/test_ep3.py -v
# Después de los análisis reales del pipeline:
python scripts/compliance_gate.py
```

`reports/negative-gate-tests/` muestra la salida 0 del caso sano y la salida 1 de los seis casos negativos. Son pruebas controladas, no evidencia de una vulnerabilidad real detectada. El JUnit documenta que las aserciones se ejecutaron. El workflow usa el mismo script de gate y no ejecuta `build` si `quality` falla. Además, `.github/workflows/blocking-demo.yml` ejecuta el gate real en un job con evidencia sintética claramente marcada. Ese job debe fallar y su dependiente `deployment` debe quedar `skipped`. Se ejecuta en `verification/ep3-critical-block` o mediante `workflow_dispatch`; no introduce vulnerabilidades en la aplicación. Que esta demostración quede roja es el resultado esperado, separado del CI normal verde de `main`.

```bash
# Ejecución manual de la demostración en la rama de verificación:
gh workflow run blocking-demo.yml --ref verification/ep3-critical-block -f scenario=vulnerability
# También admite coverage y sonar.
```

## Reproducir Kubernetes

Los binarios kind 0.30.0, kubectl 1.34.0 y Docker deben estar disponibles. El workflow instala las versiones declaradas. Desde la raíz, con una imagen ya construida del commit:

```bash
kind create cluster --name gmcomponents --image kindest/node:v1.34.0 --config deploy/kubernetes/kind.yaml --wait 120s
kind load docker-image "$APP_IMAGE" --name gmcomponents
# false por defecto para uso normal. CI usa true para probar telemetría explícita.
EP3_SELF_TEST=true bash scripts/deploy_kubernetes.sh
# Ejecutar smoke en ambos pods y generar/publicar métricas CI como hace el workflow.
python scripts/check_monitoring.py --output reports/kubernetes/monitoring.json
python scripts/check_kubernetes.py
bash scripts/collect_kubernetes.sh
kind delete cluster --name gmcomponents
```

`check_kubernetes.py` provoca una caída controlada y elimina un pod: utilizarlo exclusivamente en el entorno de evaluación. El dashboard Kubernetes tiene UID `gmcomponents-kubernetes`, disponible mediante el túnel en `http://127.0.0.1:3000/d/gmcomponents-kubernetes`. Los servicios son ClusterIP/headless; no se crea LoadBalancer ni exposición pública. Los túneles son locales al runner y desaparecen al finalizarlo.

Los Deployments usan readiness/liveness/startup probes, límites de CPU/memoria, usuario no root, filesystem de solo lectura, `seccomp: RuntimeDefault`, capacidades eliminadas y `allowPrivilegeEscalation=false`. El namespace impone Pod Security Restricted. La memoria y los datos temporales usan `emptyDir`: reiniciar un pod no conserva su estado. Prometheus/Loki tienen retención configurada de siete días mientras dure el entorno; GitHub conserva los artefactos después de eliminar el clúster.

## Límites y validación

- kind es temporal. Azure K3s permanece mientras la VM esté encendida. El job 10 no se ejecutó en #61; se usó el script manualmente.
- En kind, las trazas/memoria de pods y el historial interno desaparecen al eliminar el clúster; los artefactos conservan evidencia. Azure usa PVC para Prometheus, Loki y Grafana; no se acredita persistencia compartida de sesiones ni respaldos de producción.
- La validación funcional de CI usa servicios externos simulados de manera explícita; FAISS, memoria, aplicación, contenedores, Kubernetes, métricas y logs son reales. La opción `live_validation` previa se conserva para exigir catálogo/embeddings/Groq reales cuando se proporcione el secreto correspondiente en Actions.
- También pasó el smoke local con catálogo, embeddings y Groq reales, usando `GROQ_MODEL=openai/gpt-oss-120b`. Se verificaron FAISS, análisis, caché, chat y cinco páginas. `GROQ_MODEL` es un identificador de modelo; `GROQ_API_KEY` es la credencial. El código rechaza una clave colocada en la variable de modelo sin mostrar su contenido.
- No se configuraron reglas remotas de branch protection ni se declara certificación normativa. El cumplimiento de esta evaluación se implementa mediante scripts y gates automatizados; las conclusiones/reflexiones individuales deben escribirlas los integrantes.
- Validación local: 38 pruebas aprobadas, cobertura 94,67%, análisis de configuración y auditoría de dependencias. El resultado definitivo del despliegue corresponde al workflow del commit publicado. Revisar los artefactos `01-Pruebas-y-seguridad`, `02-Graficos-y-metricas-locales`, `03-Kubernetes-graficos-logs-y-alertas` y el workflow negativo independiente; un pipeline anterior verde no valida estos cambios.

## Uso de IA

Codex y ChatGPT (OpenAI) se usaron como apoyo en la revisión de la pauta, código, scripts, pruebas, evidencias y documentación. Las reflexiones y justificaciones personales quedan a cargo de cada integrante. Referencia: [Uso de IA en Duoc UC](https://bibliotecas.duoc.cl/ia).
