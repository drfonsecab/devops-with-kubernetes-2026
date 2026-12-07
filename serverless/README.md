# Serverless with Knative Serving + Kourier (Exercise 5.6)

Instalación de **Knative Serving `v1.24.1`**, capa de red **Kourier `v1.24.2`** y **Magic DNS (`sslip.io`)** sobre un clúster dedicado `k3d` (`knative`, sin Traefik y con Kubernetes `v1.34.1+k3s1`) para **DevOps with Kubernetes 2026** (Chapter 6, Ejercicio **5.6**).

## 1. Creación del clúster `k3d` para Knative
```bash
# Detener (sin eliminar) el clúster anterior para liberar puertos 8081 y 8082
k3d cluster stop k3s-default

# Crear clúster dedicado knative sin Traefik (Kubernetes v1.34.1)
k3d cluster create knative \
  --port 8082:30080@agent:0 \
  -p 8081:80@loadbalancer \
  --agents 2 \
  --k3s-arg "--disable=traefik@server:0" \
  --image rancher/k3s:v1.34.1-k3s1

kubectl get nodes
```

## 2. Instalación de Knative Serving + Kourier + Magic DNS (`sslip.io`)
```bash
# 1. CRDs y core de Knative Serving (v1.24.1)
kubectl apply --server-side -f https://github.com/knative/serving/releases/download/knative-v1.24.1/serving-crds.yaml
kubectl apply --server-side -f https://github.com/knative/serving/releases/download/knative-v1.24.1/serving-core.yaml

# 2. Capa de red Kourier (v1.24.2) y configuración en config-network
kubectl apply --server-side -f https://github.com/knative-extensions/net-kourier/releases/download/knative-v1.24.2/kourier.yaml
kubectl patch configmap/config-network \
  --namespace knative-serving \
  --type merge \
  --patch '{"data":{"ingress-class":"kourier.ingress.networking.knative.dev"}}'

# 3. Magic DNS (sslip.io)
kubectl apply -f https://github.com/knative/serving/releases/download/knative-v1.24.1/serving-default-domain.yaml
```

### Diagnóstico y solución del `CrashLoopBackOff` en `knative-serving`
Al arrancar en `k3s:v1.34.1-k3s1`, los pods `controller`, `webhook` y `net-kourier-controller` cayeron en `CrashLoopBackOff` (y el job `default-domain` falló al no encontrar endpoints de `webhook`). La inspección de logs mostró exactamente:
```text
"message":"Version check failed",
"error":"kubernetes version \"1.34.1+k3s1\" is not compatible, need at least \"1.35.0-0\" (this can be overridden with the env var \"KUBERNETES_MIN_VERSION\")"
```
**Solución aplicada:**
```bash
kubectl set env deployment --all -n knative-serving KUBERNETES_MIN_VERSION=1.34.0-0
kubectl delete job default-domain -n knative-serving
kubectl apply -f https://github.com/knative/serving/releases/download/knative-v1.24.1/serving-default-domain.yaml
```
Tras el ajuste, todos los pods de `knative-serving` (`activator`, `autoscaler`, `controller`, `net-kourier-controller`, `webhook`) y `kourier-system` (`3scale-kourier-gateway`) quedaron en `1/1 Running`, y `default-domain` terminó `Completed` registrando `172.21.0.3.sslip.io` en `config-domain`.

## 3. Tutoriales Oficiales (`examples/`)
1. **Deploying a Knative Service ([`examples/hello-service.yaml`](./examples/hello-service.yaml)):**
   ```bash
   kubectl apply -f examples/hello-service.yaml
   kubectl get ksvc hello
   curl -H "Host: hello.default.172.21.0.3.sslip.io" http://localhost:8081
   # -> Hello World!
   ```
2. **Autoscaling (Scale-to-zero y Scale-up):**
   - Tras `57s` de inactividad (`autoscaling.knative.dev/window: "30s"`), `hello` escaló a **0 pods** (`No resources found in default namespace`).
   - Una nueva petición `curl` activó el **cold start** automático levantando un nuevo pod (`2/2 Running`) y respondiendo `Hello World!`.
3. **Traffic splitting ([`examples/hello-traffic-split.yaml`](./examples/hello-traffic-split.yaml)):**
   - Se desplegó la revisión `hello-v2` (`TARGET: "Knative v2"`) dividiendo el tráfico **50% `hello-v1` / 50% `hello-v2`**.
   - Sobre 20 peticiones reales se obtuvieron exactamente **10 `Hello World!`** y **10 `Hello Knative v2!`**.
4. **Clean up:** `kubectl delete ksvc hello -n default`.
