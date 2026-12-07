# Istio Service Mesh — Ambient Mode + Kiali (Exercise 5.2)

Instalación de **Istio 1.32.1** en modo **Ambient** (sin sidecars) sobre `k3d`, conectado a **Kiali v2.34.1** y a nuestra instancia existente de **Prometheus** en el namespace `monitoring` (`prom-prometheus-server.monitoring:80`).

## 1. Instalación de Istio Ambient Mode en `k3d`
En `k3d` (k3s v1.35.5), `containerd` busca binarios y configuraciones CNI en `/var/lib/rancher/k3s/data/cni` y `/var/lib/rancher/k3s/agent/etc/cni/net.d`. Además, los CRDs estándar de **Kubernetes Gateway API** (`v1.4.0`) ya están presentes en el clúster (si no existen, se instalan con `kubectl apply --server-side -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.6.3/standard-install.yaml`).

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

## 2. Despliegue de Kiali conectado a Prometheus (`monitoring`)
El archivo [`kiali.yaml`](./kiali.yaml) proviene de `samples/addons/kiali.yaml` (Istio `1.32.1`) con el bloque `external_services.prometheus` apuntando al servicio de Prometheus ya desplegado en el ejercicio 2.10:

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

El job `kubernetes-pods` de `prom-prometheus-server` recolecta automáticamente los pods anotados con `prometheus.io/scrape: "true"` (`istiod`, `istio-cni-node`, `ztunnel`, Gateways y Waypoint proxies), alimentando el grafo de Kiali con métricas L4 (`ztunnel`) y L7 (`waypoint` / Gateway).

```bash
# Aplicar Kiali y verificar
kubectl apply --server-side -f kiali.yaml
kubectl rollout status deployment/kiali -n istio-system

# Abrir la UI local de Kiali (http://localhost:20001/kiali)
kubectl port-forward svc/kiali -n istio-system 20001:20001
```

## 3. Ejecución del tutorial Bookinfo + Clean up
1. Se creó el namespace `bookinfo` con `istio.io/dataplane-mode=ambient` y se desplegaron `bookinfo.yaml`, `bookinfo-versions.yaml` y `bookinfo-gateway.yaml` (anotado con `networking.istio.io/service-type=ClusterIP` para evitar conflictos con Traefik en `localhost:8081`).
2. Se desplegó el **waypoint proxy** (`istioctl waypoint apply -n bookinfo --enroll-namespace --wait`) y se aplicaron una `AuthorizationPolicy` L7 y un `HTTPRoute` de división de tráfico (`90% reviews-v1` / `10% reviews-v2`).
3. Tras generar tráfico hacia `/productpage`, Prometheus registró el reparto exacto (`reviews-v1: 28`, `reviews-v2: 3`, `reviews-v3: 0`) y la API de Kiali construyó el grafo completo (`9` nodos y `12` aristas L4/L7).
4. Finalmente se ejecutó **Clean up** (`kubectl delete namespace bookinfo`), dejando Istio Ambient, Gateway API y Kiali listos y saludables en `istio-system`.
