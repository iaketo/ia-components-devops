# IE2 e IE3 — Despliegue en Azure

## Trazabilidad

- [CI/CD #61 — ejecución 46177433590](https://github.com/iaketo/ia-components-devops/actions/runs/46177433590).
- Commit aprobado y desplegado: `ce9ab897dd17ee2e576d99c3b1437c03b99e327b`.
- Imagen aprobada: `ghcr.io/iaketo/ia-components-devops@sha256:1b963a4601971e09c6544e997a93877bc11f9c57e8cf681d3d49670a1214a59e`.
- [Aplicación HTTPS](https://gmcomponents-1cca08c0d2.westus2.cloudapp.azure.com) (requiere credenciales entregadas por separado).
- [Comprobación pública de salud](https://gmcomponents-1cca08c0d2.westus2.cloudapp.azure.com/_stcore/health).

## Resultados observados al desplegar

| Comprobación | Resultado |
|---|---|
| Kubernetes K3s | v1.34.13+k3s1; nodo Ready |
| Deployments | 9 disponibles |
| Pods | 10/10 Running, 1/1 Ready, 0 reinicios en los pods listados |
| GM Components | 2/2 réplicas disponibles |
| Prometheus | 2 réplicas UP; sonda de gateway = 1 |
| Cobertura del CI | 94.67% |
| Duración medida del despliegue | 94 s |
| Grafana | 12.1.1; base de datos OK |
| Loki | ready |
| HTTPS | Health: ok; raíz: HTTP 401 (autenticación requerida) |

[Extracto del registro de despliegue](despliegue-verificado.txt). Los nombres de los pods y los resultados se conservan; se omiten las direcciones internas y otros campos de red innecesarios. Los valores corresponden a la verificación puntual del despliegue, no a un SLA histórico.

## Alcance

El pipeline de GitHub Actions construyó, verificó y publicó la imagen por digest. El job 10 estaba deshabilitado; la actualización de Azure se inició manualmente mediante `scripts/deploy_azure.sh`, que automatizó la aplicación de manifiestos y las verificaciones. El clúster K3s en Azure es independiente del clúster kind temporal de CI. Este registro no acredita por sí solo una prueba funcional del agente después de actualizarlo ni alta disponibilidad ante la pérdida del nodo.

## Evidencias visuales

[Capturas del 28 de noviembre de 2026 y explicación de sus resultados](CAPTURAS.md).
