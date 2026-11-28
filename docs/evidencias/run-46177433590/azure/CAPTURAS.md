# Evidencias visuales — Azure K3s

Capturas originales aportadas por el equipo el 28 de noviembre de 2026. La revisión desplegada y las verificaciones puntuales están en [el informe de despliegue](README.md).

## IE1 e IE3 — Monitoreo y dashboards

### Dashboard general

![Dashboard Grafana](grafana-general.png)

La captura muestra 100% en el indicador del gateway, dos réplicas con métricas, cobertura redondeada al 94,7%, CPU y memoria por réplica, errores y latencia P95. El 100% es una lectura del panel, no una garantía de disponibilidad histórica. El gráfico conserva series de pods anteriores en la ventana de 15 minutos. El panel de duración muestra 2,05 minutos, mientras el registro puntual del despliegue documenta 94 segundos. Se conservan ambos valores originales; no está acreditado que correspondan a la misma muestra o agregación. La fecha de última publicación de CI visible es 2026-11-28 16:22:37.

### Prometheus

![Targets de Prometheus](prometheus-targets.png)

Cuatro endpoints de scrape UP: Pushgateway (job ci), Blackbox (gateway-health) y dos réplicas de GM Components. El estado UP acredita el scrape de estos targets, no por sí solo todos los microservicios ni la disponibilidad histórica.

### Logs, tasa de errores y ejecuciones

![Logs y errores](grafana-logs-y-errores.png)

Se observan dos eventos `agent_run`, uno exitoso (`ok=true`) y uno fallido (`ok=false`), con `trace_id` y duración. La tasa de errores varía en el intervalo mostrado. El panel de alertas activas indica `No data`; no acredita una alerta disparada. Para la prueba controlada de alertas y recuperación, consultar el [informe Kubernetes CI](../03-Kubernetes-graficos-logs-y-alertas/EVIDENCIA.md) y el artefacto original de la ejecución #61.

### Detalle de un registro centralizado

![Traza Loki](loki-traza-detalle.png)

Registro con operación `analizar_componentes`, estado exitoso, duración 8677,52 ms, namespace, pod y trace_id. Esta captura acredita correlación de logs, no un sistema independiente de trazado distribuido ni registros de ambos pods por sí sola.

## IE2 — Infraestructura cloud y aplicación

### Máquina virtual en ejecución

![Azure VM](azure-maquina-virtual.png)

Azure Portal muestra `gmcomponents-ev3`, West US 2, Linux, Standard B2s v2 y estado En ejecución. Los diez pods y sus estados se acreditan en el [registro del despliegue](despliegue-verificado.txt).

### Aplicación HTTPS

![Aplicación desplegada](aplicacion-azure.png)

La interfaz de GM Components se muestra cargada en el dominio Azure. Esta captura no muestra la respuesta completa de un análisis; el registro exitoso en Loki complementa la prueba. URL: [GM Components](https://gmcomponents-1cca08c0d2.westus2.cloudapp.azure.com) (acceso autenticado; credenciales fuera del repositorio).

## Alcance y selección

Se conservaron seis capturas originales sin alterar sus píxeles. Se excluyó una captura duplicada que estaba titulada como alertas, y otra vista de Azure con identificador de suscripción visible. Las capturas son manuales del servidor Azure, no capturas automáticas del entorno CI.
