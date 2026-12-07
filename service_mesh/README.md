# Istio Service Mesh — Ambient Mode + Kiali + Log App 75/25 Split (Exercises 5.2 & 5.3)

Instalación de **Istio 1.32.1** en modo **Ambient** (sin sidecars) sobre `k3d`, conectado a **Kiali v2.34.1** y a nuestra instancia existente de **Prometheus** en el namespace `monitoring` (`prom-prometheus-server.monitoring:80`), junto con la edición Service Mesh de `log_output` + `greeter` con división de tráfico **75% / 25%**.

---

## Ejercicio 5.2: Istio Ambient Mode + Kiali + Bookinfo

### 1. Instalación de Istio Ambient Mode en `k3d`
En `k3d` (k3s v1.35.5), `containerd` busca binarios y configuraciones CNI en `/var/lib/rancher/k3s/data/cni` y `/var/lib/rancher/k3s/agent/etc/cni/net.d`. Los CRDs estándar de **Kubernetes Gateway API** (`v1.4.0`) ya están presentes en el clúster (si no existen, se instalan con `kubectl apply --server-side -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.6.3/standard-install.yaml`).

```bash
# Verificar versión de istioctl
istioctl version --remote=false

# Instalar Istio en modo Ambient adaptado a las rutas CNI de k3d
istioctl install \
  --set profile=ambient \
  --set values.global.platform=k3d \
  --set values.cni.cniBinDir=/var/lib/rancher/k3s/data/cni \
  --set values.cni.cniConfDir=/var/lib/rancher/k3s/agent/etc/cni/net.d \
  --skip-confirmation

# Verificar pods en istio-system (istiod, istio-cni-node, ztunnel)
kubectl get pods -n istio-system
```

### 2. Despliegue de Kiali conectado a Prometheus (`monitoring`)
El archivo [`kiali.yaml`](./kiali.yaml) proviene de `samples/addons/kiali.yaml` (Istio `1.32.1`) con el bloque `external_services.prometheus` apuntando al servicio de Prometheus desplegado en `monitoring`:

```yaml
external_services:
  custom_dashboards:
    enabled: true
  prometheus:
    enabled: true
    url: http://prom-prometheus-server.monitoring:80
  tracing:
    enabled: false
```

El job `kubernetes-pods` de `prom-prometheus-server` recolecta automáticamente los pods anotados con `prometheus.io/scrape: "true"` (`istiod`, `istio-cni-node`, `ztunnel`, Gateways y Waypoint proxies), alimentando el grafo de Kiali con métricas L4 y L7.

```bash
# Aplicar Kiali y verificar
kubectl apply --server-side -f kiali.yaml
kubectl rollout status deployment/kiali -n istio-system

# Abrir la UI local de Kiali (http://localhost:20001/kiali)
kubectl port-forward svc/kiali -n istio-system 20001:20001
```

### 3. Tutorial Bookinfo + Clean up
1. Se creó el namespace `bookinfo` (`istio.io/dataplane-mode=ambient`) con `bookinfo.yaml`, `bookinfo-versions.yaml`, `bookinfo-gateway.yaml` (`ClusterIP`) y `waypoint` proxy (`istioctl waypoint apply -n bookinfo --enroll-namespace --wait`).
2. Se probaron `AuthorizationPolicy` L7 y `HTTPRoute` (`90% reviews-v1` / `10% reviews-v2`), validados en Prometheus (`reviews-v1: 28`, `reviews-v2: 3`, `reviews-v3: 0`) y en el grafo de Kiali (`9` nodos, `12` aristas).
3. Se ejecutó *Clean up* (`kubectl delete namespace bookinfo`), manteniendo Istio Ambient, Gateway API y Kiali saludables.

---

## Ejercicio 5.3: Log app, the Service Mesh Edition (`log-mesh`)

Para no interferir con el namespace `exercises` gestionado por ArgoCD (`selfHeal: true`), esta edición se despliega en el namespace dedicado **`log-mesh`** (con `istio.io/dataplane-mode=ambient` y un **waypoint proxy** para habilitar enrutamiento L7).

### Manifiestos en [`log_app/`](./log_app/)
- `namespace.yaml`: Namespace `log-mesh` en modo Ambient.
- `greeter-v1.yaml` / `greeter-v2.yaml`: Deployments `greeter-dep-v1` / `greeter-dep-v2` (`app: greeter`, `version: v1/v2`) y Services `greeter-svc-1` / `greeter-svc-2`.
- `greeter-svc.yaml`: Service padre `greeter-svc` (`port: 80 -> 8080`, `name: http`).
- `greeter-httproute.yaml`: `HTTPRoute` (`gateway.networking.k8s.io/v1`) con `parentRefs` apuntando a `Service/greeter-svc` dividiendo el tráfico **75% a `greeter-svc-1` y 25% a `greeter-svc-2`**.
- `log-output.yaml`: `ConfigMap` (`PING_PONG_URL: http://ping-pong-svc.exercises.svc.cluster.local:2345/pings`, `GREETER_URL: http://greeter-svc`), `Deployment` `log-output-dep` (`log-writer` + `log-reader:5.3`) y `Service` `log-output-svc`.
- `gateway.yaml`: `Gateway` `log-output-gateway` (`gatewayClassName: istio`, anotado `networking.istio.io/service-type: ClusterIP`) + `HTTPRoute` `log-output-route` hacia `log-output-svc:80`.

### Despliegue y Verificación
```bash
# 1. Construir e importar imágenes en k3d
docker build -t greeter:5.3 ../greeter
docker build -t log-reader:5.3 ../log_output/reader
k3d image import greeter:5.3 log-reader:5.3 -c k3s-default

# 2. Crear namespace, waypoint proxy y aplicar manifiestos
kubectl apply -f log_app/namespace.yaml
istioctl waypoint apply -n log-mesh --enroll-namespace --wait
kubectl apply -f log_app/greeter-v1.yaml -f log_app/greeter-v2.yaml -f log_app/greeter-svc.yaml \
  -f log_app/greeter-httproute.yaml -f log_app/log-output.yaml -f log_app/gateway.yaml

# 3. Exponer el Gateway localmente y probar 100 peticiones (75% v1 / 25% v2)
kubectl port-forward svc/log-output-gateway-istio -n log-mesh 18085:80
curl http://localhost:18085/

# 4. Abrir Kiali en http://localhost:20001/kiali (namespace: log-mesh)
kubectl port-forward svc/kiali -n istio-system 20001:20001
```
