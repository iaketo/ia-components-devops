# Evidencias visuales — Azure K3s

Capturas del 28 de noviembre de 2026. [Registro de despliegue](README.md).

## IE1 e IE3 — Monitoreo y dashboards

### Dashboard general

![Dashboard Grafana](grafana-general.png)

Gateway al 100% en la captura, dos réplicas y cobertura del 94,7%. Se ven CPU, RAM, errores y latencia P95, con series de pods anteriores en los últimos 15 minutos. Grafana indica 2,05 min de despliegue; el registro indica 94 s. No se confirmó que sean la misma medición. Última publicación CI: 2026-11-28 16:22:37.

### Prometheus

![Targets de Prometheus](prometheus-targets.png)

Cuatro targets UP: Pushgateway (ci), Blackbox (gateway-health) y las dos réplicas de GM Components. UP indica que Prometheus pudo consultar esos endpoints.

### Logs, tasa de errores y ejecuciones

![Logs y errores](grafana-logs-y-errores.png)

Dos eventos `agent_run` (uno exitoso y otro fallido), con `trace_id` y duración. El panel de alertas muestra `No data`. La prueba de alerta y recuperación está en [Kubernetes CI](../03-Kubernetes-graficos-logs-y-alertas/EVIDENCIA.md) y sus artefactos.

### Detalle de un registro centralizado

![Traza Loki](loki-traza-detalle.png)

Log de `analizar_componentes`: ejecución exitosa, 8677,52 ms, namespace, pod y `trace_id`. Corresponde a un pod, no a una traza distribuida entre servicios.

## IE2 — Infraestructura cloud y aplicación

### Máquina virtual en ejecución

![Azure VM](azure-maquina-virtual.png)

Azure Portal muestra `gmcomponents-ev3`, West US 2, Linux, Standard B2s v2 y estado En ejecución. Los diez pods y sus estados se acreditan en el [registro del despliegue](despliegue-verificado.txt).

### Aplicación HTTPS

![Aplicación desplegada](aplicacion-azure.png)

La interfaz de GM Components se muestra cargada en el dominio Azure. Esta captura no muestra la respuesta completa de un análisis; el registro exitoso en Loki complementa la prueba. URL: [GM Components](https://gmcomponents-1cca08c0d2.westus2.cloudapp.azure.com) (acceso autenticado; credenciales fuera del repositorio).

## Alcance y selección

Seis capturas manuales de Azure, sin editar. Se omitió una duplicada y otra que mostraba el ID de suscripción.
