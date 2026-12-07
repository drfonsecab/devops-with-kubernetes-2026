# Ping-Pong Application

Aplicación contadora de peticiones HTTP con persistencia en PostgreSQL, `readinessProbe` y despliegue progresivo **Canary con Argo Rollouts + `AnalysisTemplate`** desarrollada para el curso **DevOps with Kubernetes 2026**, desplegada en el namespace `exercises`.

## Instalación de Argo Rollouts
```bash
kubectl create namespace argo-rollouts
kubectl apply --server-side --force-conflicts -n argo-rollouts \
  -f https://github.com/argoproj/argo-rollouts/releases/latest/download/install.yaml
kubectl rollout status deployment/argo-rollouts -n argo-rollouts
```

## Estrategia Canary y `AnalysisTemplate` (Ejercicio 4.4)
- **`manifests/rollout.yaml`**: Reemplaza el antiguo `Deployment` por un `Rollout` (`ping-pong-dep`, `replicas: 2`) con estrategia `canary`:
  1. `setWeight: 50`
  2. `analysis` referenciando `templateName: cpu-usage-rate`
- **`manifests/analysistemplate.yaml`**: Consulta a Prometheus (`http://prom-prometheus-server.monitoring.svc.cluster.local:80`) la suma de la tasa de uso de CPU en una ventana de 5 minutos para todos los contenedores en `exercises`:
  ```promql
  sum(rate(container_cpu_usage_seconds_total{namespace="exercises", container!=""}[5m]))
  ```
  Con condición `successCondition: result[0] < 0.5` (`initialDelay: 30s`, `interval: 10s`, `count: 2`, `failureLimit: 0`).

### Evidencia de Pruebas (Rollback y Promoción)
- **Fase A (umbral bajo `result[0] < 0.00001`):** `AnalysisRun` `ping-pong-dep-66dd8ff9cf-2-1` midió `[0.02317]` cores -> **`Failed`** -> `Rollout` abortado (`RolloutAborted`) y revertido automáticamente a la revisión estable.
- **Fase B (umbral normal `result[0] < 0.5`):** `AnalysisRun` `ping-pong-dep-5f9bb9bcbf-3-1` midió `[0.00883]` cores -> **`Successful`** -> `Rollout` promovido a **`Healthy`** (`2/2` disponibles).

## Despliegue y Verificación (Namespace `exercises`)
```bash
kubectl apply -f manifests/
kubectl get rollout,analysisrun,po -n exercises
curl http://localhost:8081/pingpong
```
