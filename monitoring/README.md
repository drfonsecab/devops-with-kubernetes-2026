# Monitoring Stack (Prometheus, Loki, Alloy & Grafana)

Configuración declarativa mediante Helm para el stack de observabilidad del curso **DevOps with Kubernetes 2026** (Ejercicio 2.10), desplegado en el namespace `monitoring`.

## Archivos de Valores
- `prom-values.yaml`: Prometheus server (sin Alertmanager ni Pushgateway).
- `loki-values.yaml`: Grafana Loki en modo `SingleBinary` con almacenamiento `filesystem`.
- `k8smon-values.yaml`: Grafana `k8s-monitoring` desplegando Alloy (`alloy-singleton` DaemonSet con `filesystem-log-reader`) enviando logs de todos los pods a `http://loki-gateway.monitoring.svc.cluster.local/loki/api/v1/push` (`tenantId: "1"`).
- `grafana-values.yaml`: Grafana con contraseña `admin` y datasources preconfigurados para **Prometheus** (`http://prom-prometheus-server`) y **Loki** (`http://loki-gateway.monitoring.svc.cluster.local` con header `X-Scope-OrgID: 1`).

## Instalación con Helm (en orden de dependencias)
```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# 1. Prometheus
helm upgrade --install prom prometheus-community/prometheus \
  --namespace monitoring --create-namespace \
  --values monitoring/prom-values.yaml

# 2. Loki (SingleBinary)
helm upgrade --install loki grafana/loki \
  --namespace monitoring \
  --values monitoring/loki-values.yaml

# Esperar a que Loki y el gateway estén listos
kubectl rollout status statefulset/loki -n monitoring
kubectl rollout status deployment/loki-gateway -n monitoring

# 3. Grafana k8s-monitoring (Alloy DaemonSet para recolección de logs)
helm upgrade --install k8smon grafana/k8s-monitoring \
  --namespace monitoring \
  --values monitoring/k8smon-values.yaml

# 4. Grafana
helm upgrade --install grafana grafana/grafana \
  --namespace monitoring \
  --values monitoring/grafana-values.yaml
```

## Verificación del Stack
```bash
helm list -n monitoring
kubectl get pods,svc -n monitoring
```

## Acceso Local a Grafana
```bash
kubectl port-forward --namespace monitoring svc/grafana 3000:80
```
Luego abre `http://localhost:3000` en el navegador (`usuario: admin`, `contraseña: admin`).

## Consultas de Verificación en Grafana Explore
- **LogQL (Loki) — Todos los logs del proyecto:**
  ```logql
  {namespace="project"}
  ```
- **LogQL (Loki) — Filtrar TODOs rechazados por exceder 140 caracteres:**
  ```logql
  {namespace="project"} |= "Rejected"
  ```
- **PromQL (Prometheus) — Pods corriendo por namespace:**
  ```promql
  count by (namespace) (kube_pod_status_phase{phase="Running"})
  ```

---

## Ejercicio 4.3: Prometheus (`kube_pod_info`)

### Acceso Local a Prometheus
```bash
kubectl port-forward svc/prom-prometheus-server -n monitoring 9090:80
```
Luego abre `http://localhost:9090`.

### Consulta PromQL (Pods creados por `StatefulSet`)
- **En este clúster (namespace `monitoring`):**
  ```promql
  count(kube_pod_info{created_by_kind="StatefulSet", namespace="monitoring"})
  ```
- **Equivalente literal del enunciado (si el namespace es `prometheus`):**
  ```promql
  count(kube_pod_info{created_by_kind="StatefulSet", namespace="prometheus"})
  ```

### Resultado real verificado vía API (`/api/v1/query`)
```json
{"status":"success","data":{"resultType":"vector","result":[{"metric":{},"value":[1796604231.887,"3"]}]}}
```
Los 3 pods contabilizados en `monitoring` son `loki-0`, `loki-chunks-cache-0` y `loki-results-cache-0` (guardado también en `monitoring/prometheus_query_4.3.txt`).
