# GM Components — DevOps, CI/CD y observabilidad (EV2 y EV3)

<!-- EV3-ENTREGA-FINAL -->
## EV3: entrega y evidencias

- [Sistema en Azure](https://gmcomponents-1cca08c0d2.westus2.cloudapp.azure.com) (acceso con credenciales entregadas por separado).
- [Ejecución #61 de GitHub Actions](https://github.com/iaketo/ia-components-devops/actions/runs/46177433590).
- [Evidencias por indicador](docs/evidencias/run-46177433590/ENTREGA.md).
- [Documentación técnica](docs/evaluacion_3_observabilidad.md).

| Resultado | Valor |
|---|---|
| CI/CD #61 | 9 jobs aprobados, job 10 omitido |
| Cobertura | 94,67% (mínimo 80%) |
| Azure K3s | 10 pods Running, 2 réplicas de la aplicación |
| Despliegue Azure | 94 s; health HTTPS OK |

Commit: `ce9ab897dd17ee2e576d99c3b1437c03b99e327b`. La imagen publicada en GHCR se desplegó en Azure con `scripts/deploy_azure.sh`, iniciado manualmente. El clúster kind de CI es temporal; la VM Azure permanece disponible mientras esté encendida.

| Indicador | Peso | Evidencia |
|---|---:|---|
| IE1 Monitoreo y logs | 20% | [Grafana, Prometheus y Loki](docs/evidencias/run-46177433590/azure/CAPTURAS.md) |
| IE2 Orquestación cloud | 20% | [Azure](docs/evidencias/run-46177433590/azure/README.md), [Kubernetes CI](docs/evidencias/run-46177433590/03-Kubernetes-graficos-logs-y-alertas/EVIDENCIA.md) |
| IE3 Dashboards | 10% | [Métricas](docs/evidencias/run-46177433590/azure/CAPTURAS.md) |
| IE4 Documentación | 10% | [Arquitectura y procedimiento](docs/evaluacion_3_observabilidad.md) |
| IE5 Cumplimiento | 20% | [Pruebas y seguridad](docs/evidencias/run-46177433590/01-Pruebas-y-seguridad/EVIDENCIA.md) |
| IE6 Bloqueo | 20% | [Fallo de SonarQube y corrección](docs/evidencias/run-46177433590/pipeline/README.md) |

![Grafana en Azure](docs/evidencias/run-46177433590/azure/grafana-general.png)

![Pipeline #61](docs/evidencias/run-46177433590/pipeline/pipeline-main-61.png)

Las capturas de Azure son manuales. Los resultados de CI están en los artefactos de Actions.
<!-- /EV3-ENTREGA-FINAL -->


**[ÍNDICE DE EVIDENCIAS EV3 — IE1 a IE6](docs/evidencias/README.md)**


La aplicación Streamlit analiza compatibilidad de hardware usando el catálogo de GM Components, FAISS, embeddings y Groq. El pipeline prueba la aplicación, audita dependencias, analiza el código con SonarQube y verifica dos réplicas en Docker Compose. Después despliega la misma imagen en Kubernetes real con kind dentro de un runner cloud efímero de GitHub Actions, con métricas, logs centralizados, dashboards y pruebas controladas de recuperación.

## Acceso rápido: servicios y paneles

**[ABRIR ÍNDICE DE GRÁFICOS, MÉTRICAS, LOGS Y KUBERNETES](monitoring/README.md)**

| Quiero ver… | Acceso |
|---|---|
| Gráficos y métricas de mi aplicación | [Grafana en mi PC](http://localhost:3000/d/gmcomponents-ep3) |
| Estado de los servicios | [Prometheus: servicios disponibles](http://localhost:9090/targets) |
| Pruebas y reportes de GitHub | [EV3: gráficos, métricas y pruebas](https://github.com/iaketo/ia-components-devops/actions/workflows/ci.yml?query=branch%3Amain) |
| Qué es Kubernetes y dónde verlo | [Guía de Kubernetes](monitoring/README.md#qué-es-kubernetes-y-dónde-verlo) |
| Cómo ejecutarlo manualmente | [GitHub o mi PC Windows](monitoring/README.md#ejecutar-kubernetes-manualmente) |
| Accesos para Windows | [Carpeta de accesos directos](monitoring/accesos-windows/) |

Los enlaces `localhost` necesitan Docker y los servicios iniciados en tu PC. En GitHub se consultan ejecuciones y se descargan evidencias. Los ZIP nuevos tienen nombres numerados y un archivo **ABRIR-RESUMEN.html**; consulta el índice para identificar cada uno.

## Ejecutar y probar localmente

Requisitos: Python 3.11, Docker con BuildKit y Docker Compose 2.24 o posterior. No requiere GPU.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.14.1+cpu'
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest tests/ -v --cov=agent --cov=services --cov=memory --cov=observability --cov=utils --cov-report=xml:coverage.xml --cov-fail-under=80
python scripts/normalize_coverage.py
python scripts/smoke_test.py
```

El smoke test predeterminado controla las respuestas externas para ejecutarse sin secretos ni descargar modelos. Ejecuta el código real de selección, FAISS, análisis, caché, memoria, trazas, chat y las cinco páginas con Streamlit AppTest. Esta simulación **no certifica acceso a Groq ni la calidad del modelo de embeddings**.

Para usar la aplicación, configura `GROQ_API_KEY` de forma segura en el entorno o en un `.env` local ignorado por Git. `SERP_API_KEY` es opcional: sin ella hay un fallback informativo. Las variables inyectadas tienen prioridad sobre `.env`. No se usan claves `dummy`.

```bash
python scripts/run_app.py
python scripts/smoke_test.py --live
```

La validación `--live` exige un catálogo no vacío, embeddings reales, recuperación FAISS, un análisis y un chat con Groq, caché y navegación de la interfaz. Termina con código distinto de cero ante un fallo. Requiere HTTPS a `gmcomponents.onrender.com`, `api.groq.com`, `huggingface.co` y sus destinos Xet; la búsqueda opcional usa `serpapi.com`.

El modelo se selecciona con `GROQ_MODEL` y por defecto usa `openai/gpt-oss-120b`. La clave se configura en `GROQ_API_KEY`; una clave colocada por error en la variable del modelo se rechaza sin mostrar su contenido. `METRICS_ENABLED=true python scripts/run_app.py` habilita también el exporter local en el puerto 9100. El modelo anterior `llama-3.3-70b-versatile` ya no apareció en el listado de modelos de Groq durante esta validación; no basta con tener una clave para usar un modelo retirado.

## Construcción, orquestación y escalado

```bash
export VCS_REF="$(git rev-parse HEAD)"
export APP_IMAGE="gmcomponents-ev2:$VCS_REF"
docker compose config --quiet
docker compose build gmcomponents
docker compose up -d --no-build --scale gmcomponents=2 --wait --wait-timeout 180
curl --fail http://127.0.0.1:8501/_stcore/health
docker compose exec -T --index 1 gmcomponents python scripts/smoke_test.py
docker compose exec -T --index 2 gmcomponents python scripts/smoke_test.py
docker compose ps
```

El gateway Nginx publica un único puerto y distribuye peticiones a las réplicas, incluyendo WebSockets de Streamlit. La afinidad por IP ayuda a conservar las sesiones; no sustituye una sesión distribuida ni garantiza conservarla al cambiar réplicas. `APP_PORT` permite cambiar el puerto publicado. Para ajustar la capacidad:

```bash
docker compose up -d --no-build --scale gmcomponents=3 --wait
```

Cada réplica tiene límites de 1 CPU, 2 GiB y 128 procesos; el gateway tiene 0,25 CPU y 128 MiB. No hay nombres fijos de contenedor ni puertos del host por réplica. Los procesos corren sin privilegios, con filesystem de solo lectura, capacidades eliminadas y `no-new-privileges`. La escritura de memoria, trazas y caché se limita a `/data`, y temporales a `/tmp`.

Los volúmenes de `/data` son independientes por réplica: este despliegue simulado no ofrece memoria compartida entre instancias. `docker compose stop` y `start` conservan el estado de los contenedores existentes; recrearlos no garantiza recuperar el mismo volumen anónimo. Un despliegue persistente requiere diseñar almacenamiento compartido/transaccional antes de ofrecer memoria global.

```bash
docker compose down --volumes --remove-orphans
```

El comando anterior limpia el entorno simulado y elimina sus datos. No usarlo si se necesitan conservar esos datos.

### TLS en entornos con proxy

El Dockerfile verifica TLS siempre. Si el proxy usa una CA privada, pasa su **certificado público** mediante un secreto de BuildKit; no pases claves privadas ni tokens:

```bash
docker build --secret id=cloud_ca,src=/etc/ssl/certs/ca-certificates.crt --build-arg VCS_REF="$VCS_REF" -t "$APP_IMAGE" .
```

El bundle agrega confianza a las CA del sistema y permite verificar pip, Requests, HTTPX y Hugging Face. En GitHub Actions, sin proxy privado, se construye sin ese parámetro. No usar `--trusted-host`, `verify=False` ni desactivar verificaciones.

## Etapas, calidad, seguridad y trazabilidad

El workflow `.github/workflows/ci.yml` corre en pushes y PR hacia `main`/`develop`, y admite ejecución manual.

| Etapa | Comprobación | Bloqueo |
|---|---|---|
| Pruebas | Casos de catálogo, HTTP, selección, RAG, análisis, caché, memoria, chat y UI; cobertura mínima 80% de los módulos medidos | Pruebas fallidas o cobertura insuficiente |
| Dependencias | `scripts/audit_dependencies.py` consulta pip-audit sobre todas las versiones instaladas | Cualquier vulnerabilidad conocida, dependencia no auditada o error de auditoría |
| Código | SonarQube Community temporal, con credenciales aleatorias y análisis Python | Cualquier vulnerabilidad, incidencia crítica o bloqueante, o fallo del análisis |
| Cumplimiento | `scripts/compliance_gate.py` exige cobertura >=80%, auditoría completa sin vulnerabilidades y SonarQube OK | Reportes ausentes, inválidos o con incumplimientos |
| Compose | Imagen identificada por SHA, dos réplicas y Nginx; healthcheck más smoke test funcional en cada réplica | Fallo de construcción, arranque, gateway o funcionalidad |
| Kubernetes | kind 0.30.0, Kubernetes/kubectl 1.34.0, misma imagen por SHA y dos pods | Fallo de despliegue, readiness o smoke test de cualquier pod |
| Observabilidad | Prometheus, Grafana, Loki, Alloy y Alertmanager; consultas reales y ensayos controlados de caída/reposición | Telemetría incompleta, alertas no recibidas o recuperación fallida |

El job `build` tiene `needs: quality`: no se ejecuta si falla alguna comprobación de calidad/seguridad. No hay `continue-on-error` en esos controles. Un fallo crítico impide construir/desplegar la nueva versión. Las alertas operativas se evalúan en Prometheus y se reciben en Alertmanager dentro del laboratorio Kubernetes.

Dependabot revisa semanalmente dependencias Python, Docker y GitHub Actions mediante `.github/dependabot.yml`. Su configuración produce propuestas de actualización; no reemplaza el análisis bloqueante del pipeline. Las dependencias sin uso (CrewAI, LangChain, Flask y otras) se retiraron del entorno para reducir la superficie de dependencias; la aplicación usa Groq directamente.

Para ejecutar la auditoría local: `python scripts/audit_dependencies.py`. El identificador del wheel oficial `torch==2.14.1+cpu` se consulta como la versión base `2.14.1` en la base de advisories; esto no cambia el artefacto instalado ni su verificación. Así no se omite PyTorch por no existir una distribución `+cpu` en PyPI.

SonarQube se crea por ejecución, solo publica en loopback, cambia la contraseña inicial, analiza, espera el Quality Gate y elimina servidor y volúmenes al terminar. No requiere `SONAR_TOKEN` del equipo. La condición de seguridad usa todos los resultados de la ejecución, sin suprimir vulnerabilidades. El historial del servidor temporal no persiste: los reportes se conservan como artefactos de Actions.

La imagen se etiqueta con `${{ github.sha }}` y lleva la etiqueta OCI `org.opencontainers.image.revision`. Los artefactos nuevos se llaman `01-Pruebas-y-seguridad`, `02-Graficos-y-metricas-locales` y `03-Kubernetes-graficos-logs-y-alertas`. Conservan las pruebas, métricas, logs y comprobaciones de cada entorno. Todos incluyen `ABRIR-RESUMEN.html` y `REVISION.json` para identificar el commit y la ejecución; las descargas de ejecuciones antiguas mantienen sus nombres originales. Esto vincula código, controles y despliegue de la misma ejecución. La imagen se carga directamente en kind con `kind load docker-image`. Release publica la imagen por SHA en GHCR. Compose y kind se ejecutan en runners independientes y se eliminan al terminar sus respectivos jobs. Azure K3s permanece mientras la VM esté disponible.

Para validar los servicios reales desde Actions, crea el secreto de repositorio `GROQ_API_KEY` (y opcionalmente `SERP_API_KEY`) en Settings → Secrets and variables → Actions. Ejecuta manualmente el workflow `ci.yml` con `live_validation=true`. La ejecución falla si falta la clave o fallan los servicios; no se omite silenciosamente esa comprobación. Los PR y el despliegue simulado estándar no reciben secretos ni dependen de servicios externos.

La protección de ramas es una medida adicional. Los gates del pipeline funcionan sin ella.

Referencias: [Dependabot](https://docs.github.com/en/code-security/dependabot), [SonarQube](https://docs.sonarsource.com/sonarqube-server/), [pip-audit](https://github.com/pypa/pip-audit), [Docker Compose](https://docs.docker.com/compose/).

## Monitoreo y ejecución local

### Monitoreo local con Docker Compose

```bash
export COMPOSE_FILE=docker-compose.yml:docker-compose.monitoring.yml
export VCS_REF="$(git rev-parse HEAD)"
export APP_IMAGE="gmcomponents-ev2:$VCS_REF"
docker compose config --quiet
docker compose build gmcomponents
docker compose up -d --no-build --scale gmcomponents=2 --wait --wait-timeout 180
```

- Aplicación: [http://127.0.0.1:8501](http://127.0.0.1:8501).
- Grafana Compose: [dashboard EP3](http://127.0.0.1:3000/d/gmcomponents-ep3).
- Prometheus: [http://127.0.0.1:9090](http://127.0.0.1:9090).
- Pushgateway: [http://127.0.0.1:9091](http://127.0.0.1:9091).

La cobertura y duración se publican automáticamente en CI/CD. En un entorno manual, esos paneles requieren generar `reports/ci-metrics.prom` a partir de `coverage.xml` y del tiempo realmente medido, y enviarlo a Pushgateway como indica el procedimiento de EV3. Sin ejecuciones del agente, los paneles de latencia pueden no tener observaciones.

### Kubernetes cloud y centralización de logs

El workflow instala kind/kubectl, crea el clúster, carga la imagen del commit y ejecuta `scripts/deploy_kubernetes.sh`. Los manifiestos y configuraciones están en `deploy/kubernetes/`.

El namespace aplica Pod Security Restricted. Los contenedores usan usuario no root, filesystem de solo lectura, capacidades eliminadas, `seccomp: RuntimeDefault`, límites de CPU/memoria y sondas de arranque, readiness y liveness. Solo Alloy obtiene permisos para leer pods/logs del namespace.

Prometheus recoge las métricas de ambos pods. Alloy envía sus logs a Loki. Grafana utiliza ambas fuentes en un dashboard de 12 paneles con UID `gmcomponents-kubernetes`. Prometheus también envía las alertas a Alertmanager, cuyo receptor es local y no envía mensajes externos.

CI habilita `OBSERVABILITY_SELF_TEST=true` para generar una ejecución sintética exitosa y otra fallida por pod. Sus series llevan `source=self_test`; los paneles operativos y las alertas de errores filtran `source=app`. Esta carga verifica la cadena de telemetría y no representa tráfico real de usuarios.

`scripts/check_kubernetes.py` verifica los datos, provoca una caída controlada del gateway, exige la alerta y su recepción, restaura el servicio y elimina un pod para comprobar su reposición automática. Estos ensayos deben ejecutarse únicamente en el laboratorio. El procedimiento de reproducción y publicación de métricas está en [la documentación operativa de EV3](docs/evaluacion_3_observabilidad.md#reproducir-kubernetes).

Los túneles del workflow pertenecen al runner; los enlaces localhost no exponen una aplicación permanente en el computador del estudiante. El clúster y sus volúmenes `emptyDir` son efímeros. La evidencia queda en los artefactos de Actions; una instalación permanente necesitaría almacenamiento persistente y respaldos.

### Evidencias comprobadas

Revisión del código en `3066ce4e418acadba033c4a2f36e9c8272f50f5e`:

- [CI/CD completo aprobado](https://github.com/iaketo/ia-components-devops/actions/runs/44832288188): 38 pruebas, 94,67% de cobertura, 99 dependencias Python auditadas sin vulnerabilidades conocidas y SonarQube aprobado.
- Cinco pruebas de reglas de alerta aprobadas con `promtool`: espera de 30 s, desaparición de targets, una réplica disponible, primer incremento del contador de errores y exclusión de carga sintética.
- Compose y Kubernetes: smoke tests funcionales en ambas réplicas/pods, consultas de métricas y recepción de logs.
- Evidencia Kubernetes: dos exporters UP, gateway disponible, dashboard de 12 paneles y fuentes Prometheus/Loki; despliegue medido en 81 s, alerta recibida en 34,14 s y reposición del pod en 6,32 s. Son resultados de esa ejecución, no garantías de rendimiento.
- [Demostración de bloqueo](https://github.com/iaketo/ia-components-devops/actions/runs/44832290459): el gate termina con `failure` y el job dependiente con `skipped`, resultado esperado de ese workflow de prueba.
- En esta revisión se repitieron las 38 pruebas localmente con 94,67% de cobertura. La ejecución normal de CI simula los servicios externos; el smoke real de catálogo, embeddings y Groq se validó por separado usando `GROQ_MODEL=openai/gpt-oss-120b`.

## Estrategia de ramificación: GitFlow

Se optó por GitFlow como modelo de ramificación:

- **main**: código estable, listo para producción.
- **develop**: rama de integración, concentra el trabajo ya revisado antes del release.
- **feature/<nombre>**: nuevas funcionalidades, se crean desde `develop` y se integran hacia `develop` vía Pull Request.
- **hotfix/<nombre>**: correcciones urgentes, se crean desde `main` y se integran hacia `main` y `develop`.

## Convenciones de commits

Se utiliza el formato de Conventional Commits:


| Tipo       | Uso                                              |
|------------|---------------------------------------------------|
| feat       | Nueva funcionalidad                               |
| fix        | Corrección de errores                             |
| docs       | Cambios en documentación                          |
| ci         | Cambios en configuración de CI/CD                 |
| refactor   | Cambios de código que no alteran comportamiento   |

## Naming de ramas

| Prefijo    | Uso                                     | Ejemplo                              |
|------------|------------------------------------------|----------------------------------------|
| feature/   | Nueva funcionalidad                       | feature/observability-tracing          |
| hotfix/    | Corrección urgente sobre producción       | hotfix/fix-requirements                |
| develop    | Rama de integración (única, permanente)   | —                                       |
| main       | Rama de producción (única, permanente)    | —                                       |

## Flujo de merge

1. Las ramas `feature/*` se crean desde `develop` y se integran hacia `develop` mediante Pull Request.
2. Las ramas `hotfix/*` se crean desde `main` y se integran hacia `main` y `develop`.
3. Ningún cambio se sube directo a `main` o `develop`: todo pasa por Pull Request.
4. El pipeline de GitHub Actions (`.github/workflows/ci.yml`) se ejecuta en cada push a `develop`/`main` y en cada Pull Request hacia esas ramas.

## Estrategia de revisión (Pull Requests)

- Todo Pull Request debe tener al menos 1 revisor antes de aprobarse.
- El PR debe incluir una descripción breve de qué cambia y por qué.
- El revisor valida que el código cumple su propósito, los tests pasan (verificado automáticamente por GitHub Actions), y las convenciones de nombres y commits se respetan.

## Pipeline de Integración Continua (CI)

El archivo `.github/workflows/ci.yml` automatiza:

1. Descarga del código (checkout).
2. Configuración del entorno Python 3.11.
3. Instalación de dependencias CPU y herramientas de calidad (`pip install -r requirements-dev.txt`).
4. Ejecución de la batería de pruebas (`python -m pytest tests/`).

Las etapas adicionales de seguridad, Docker, despliegue y evidencias se describen arriba y están implementadas en el mismo workflow.

## Uso de inteligencia artificial

Claude (Anthropic), Codex y ChatGPT (OpenAI) se usaron como apoyo en la configuración del CI/CD, código, pruebas, evidencias y documentación. Las reflexiones y justificaciones personales deben ser redactadas por los integrantes. [Orientación Duoc UC](https://bibliotecas.duoc.cl/ia).

## Reflexiones individuales

[Nicolás Troncoso]
En la EV1, al principio me costó entender GitFlow, sobre todo diferenciar main de develop y saber desde qué rama debía crear cada tipo de trabajo, como una feature o un hotfix. Un momento que me ayudó a entenderlo fue resolver el conflicto de merge en requirements.txt: un hotfix mío y una actualización de mi compañero modificaban el mismo archivo y tuvimos que decidir qué versión debía quedar. Ese proceso relacionó el uso de ramas, los commits, los Pull Requests y la revisión de cambios con una situación concreta del proyecto.

En la EV2, el trabajo avanzó desde la organización del código hacia su validación y despliegue automatizado. El pipeline de GitHub Actions incorporó pruebas con Pytest, cobertura mínima, auditoría de dependencias y análisis con SonarQube. Después se construyó una imagen Docker identificada por el commit y se desplegaron dos réplicas detrás de Nginx mediante Docker Compose, comprobadas con healthchecks y smoke tests. Lo importante de este recorrido es poder seguir un cambio desde el repositorio hasta una aplicación desplegada y reconocer que una falla de calidad o seguridad debe impedir que esa versión continúe al despliegue.

En la EV3, el proyecto incorporó observabilidad para revisar el comportamiento de esa aplicación. Las trazas con trace_id, las métricas recogidas por Prometheus y los dashboards de Grafana permiten relacionar ejecuciones, errores, latencia y uso de recursos. Alloy y Loki centralizan los logs de los pods. El despliegue se extendió a Kubernetes real con kind en un runner cloud efímero de GitHub Actions, reutilizando la imagen validada. También se comprobaron una caída controlada del gateway, la recepción de la alerta en Alertmanager y la reposición automática de un pod eliminado. La demostración separada del gate muestra además que un incumplimiento deja omitido el job de despliegue.


[Álvaro Eyzaguirre]
Durante el desarrollo del proyecto pude aprender y aplicar GitFlow para organizar el trabajo con mi compañero. Lo que más me gustó fue la forma en que se puede revisar y aprobar el código de otra persona antes de integrarlo, ya que permite tener un mayor control sobre los cambios realizados. Esta experiencia me ayudó a entender mejor cómo GitFlow facilita el trabajo colaborativo y la integración del código entre los integrantes del equipo.
durante la ev3 logre hacer la conexion entre git y nube de azure, utilice k3s para la nube y obtuve el deploy final concreto que deseaba obtener, funcionando en base a pruebas de seguridad, luego sonarqube, docker, integracion y kubernetes con finalizacion en deploy por azure, el link para visualizar esta en este readme, considere que esta funcional ya que le integre la api key de groq para un funcionamiento optimo en sistema.
