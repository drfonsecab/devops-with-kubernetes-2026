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

## Edición Serverless con Knative Serving (Ejercicio 5.7)
En el ejercicio **5.7**, `ping_pong` se despliega como un **Knative Service** (`serving.knative.dev/v1`, nombre `pingpong`) en [`../serverless/ping_pong/ping-pong-ksvc.yaml`](../serverless/ping_pong/ping-pong-ksvc.yaml):
- `app.py` lee `PORT` con valor por defecto `8080` (inyectado automáticamente por Knative) y conserva la persistencia del contador en PostgreSQL (`ping-pong-postgres-stset`).
- La imagen local `ko.local/ping-pong:5.7` aprovecha `registries-skipping-tag-resolving` en `knative-serving` para funcionar en `k3d` sin resolución remota de digests.
- `log_output` consume el servicio mediante su **FQDN completo** (`http://pingpong.exercises.svc.cluster.local/pings`), disparando automáticamente el *cold start* desde `0` pods y conservando el contador en PostgreSQL.

## Enrutamiento con Gateway API + Envoy Gateway (Ejercicios 3.3 y 3.4)
- **Ejercicio 3.3 (*To the Gateway*):** Se reemplaza el antiguo `Ingress` por **Gateway API** en `exercises` (`ping-pong-svc` en puerto `80`, `Deployment` `ping-pong-dep` y `HTTPRoute` `ping-pong-route` enlazado a `exercises-gateway`).
- **Ejercicio 3.4 (*Rewritten routing*):** Se desacopla `ping_pong` del prefijo `/pingpong`:
  - `app.py` (`ping-pong:3.4`) responde al incremento del contador exclusivamente en `GET /` (manteniendo `/pings` y `/healthz`), devolviendo `404 Not Found` si se consulta `/pingpong` directamente al pod/service.
  - `manifests/httproute.yaml` aplica el filtro `URLRewrite` (`ReplacePrefixMatch: /`) sobre `PathPrefix: /pingpong`, reescribiendo las peticiones externas hacia `GET /` en `ping-pong-svc:80`.
```bash
docker build -t ping-pong:3.4 .
k3d image import ping-pong:3.4 -c gateway-api
kubectl apply -f manifests/postgres-secret.yaml -f manifests/postgres-statefulset.yaml \
  -f manifests/configmap.yaml -f manifests/deployment.yaml -f manifests/service.yaml -f manifests/httproute.yaml
curl -i http://localhost:8081/pingpong
```
