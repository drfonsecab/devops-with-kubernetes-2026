# Serverless with Knative Serving + Kourier (Exercises 5.6 & 5.7)

Instalación de **Knative Serving `v1.24.1`**, capa de red **Kourier `v1.24.2`** y **Magic DNS (`sslip.io`)** sobre un clúster dedicado `k3d` (`knative`, sin Traefik y con Kubernetes `v1.34.1+k3s1`), junto con el despliegue serverless de `ping_pong` conectado a `log_output` mediante FQDN (Chapter 6, Ejercicios **5.6** y **5.7**).

---

## Ejercicio 5.6: Trying serverless (Knative Serving + Kourier + Magic DNS)

### 1. Creación del clúster `k3d` para Knative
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

### 2. Instalación de Knative Serving + Kourier + Magic DNS (`sslip.io`)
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
Al arrancar en `k3s:v1.34.1-k3s1`, los pods `controller`, `webhook` y `net-kourier-controller` cayeron en `CrashLoopBackOff` (y el job `default-domain` falló al no encontrar endpoints de `webhook`). Los logs revelaron:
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
Tras el ajuste, todos los pods de `knative-serving` (`activator`, `autoscaler`, `controller`, `net-kourier-controller`, `webhook`) y `kourier-system` (`3scale-kourier-gateway`) quedaron `1/1 Running`, y `default-domain` terminó `Completed` registrando `172.21.0.3.sslip.io`.

### 3. Tutoriales Oficiales (`examples/`)
1. **Deploying a Knative Service ([`examples/hello-service.yaml`](./examples/hello-service.yaml)):** `hello` (`http://hello.default.172.21.0.3.sslip.io`) respondió `Hello World!` vía Kourier (`localhost:8081`).
2. **Autoscaling:** Escaló a **0 pods** tras `57s` de inactividad y se levantó automáticamente en un nuevo `curl` (*cold start*).
3. **Traffic splitting ([`examples/hello-traffic-split.yaml`](./examples/hello-traffic-split.yaml)):** 50% `hello-v1` / 50% `hello-v2` verificado con 20 peticiones (`10 Hello World!` / `10 Hello Knative v2!`), seguido de limpieza (`kubectl delete ksvc hello`).

---

## Ejercicio 5.7: Deploy to serverless (`ping_pong` + `log_output` en `exercises`)

Manifiestos completos en [`ping_pong/`](./ping_pong/):
- `namespace.yaml`: Namespace `exercises`.
- `postgres-secret.yaml` y `postgres-statefulset.yaml`: PostgreSQL (`postgres:16-alpine`, `local-path` 100Mi) persistiendo el contador entre ciclos de *scale-to-zero*.
- `ping-pong-ksvc.yaml`: `serving.knative.dev/v1` `Service` llamado `pingpong`:
  - Usa la imagen local **`ko.local/ping-pong:5.7`** importada en `k3d` (el prefijo `ko.local` está incluido por defecto en `registries-skipping-tag-resolving` dentro de `config-deployment` de `knative-serving`, evitando fallos de resolución de digest contra registros remotos).
  - Escucha en el puerto `PORT` inyectado automáticamente por Knative (`8080`), con `readinessProbe` en `/healthz` y `autoscaling.knative.dev/window: "30s"`, `min-scale: "0"`.
- `log-output.yaml`:
  - `ConfigMap` `log-output-config` configurando el **FQDN completo** requerido por Knative:
    `PING_PONG_URL: "http://pingpong.exercises.svc.cluster.local/pings"`.
  - `Deployment` `log-output-dep` (`log-writer` + `log-reader:5.7` con `timeout=15s` para absorber el *cold start* sin devolver `0`, y `readinessProbe` `tcpSocket` en puerto `3000` para no generar tráfico HTTP periódico hacia `pingpong` que impida el *scale-to-zero*).
  - `Service` `log-output-svc` + `Ingress` nativo de Kourier (`networking.internal.knative.dev/v1alpha1`, `host: log-output.local`).

### Despliegue y Verificación E2E
```bash
# 1. Construir e importar imágenes en el clúster knative
docker build -t ko.local/ping-pong:5.7 ../ping_pong
docker build -t log-reader:5.7 ../log_output/reader
k3d image import ko.local/ping-pong:5.7 log-reader:5.7 -c knative

# 2. Aplicar manifiestos en exercises
kubectl apply -f ping_pong/namespace.yaml
kubectl apply -f ping_pong/postgres-secret.yaml -f ping_pong/postgres-statefulset.yaml
kubectl rollout status statefulset/ping-pong-postgres-stset -n exercises
kubectl apply -f ping_pong/ping-pong-ksvc.yaml -f ping_pong/log-output.yaml

# 3. Verificar ksvc y probar /pingpong + log_output (/) vía Kourier (puerto 8081)
kubectl get ksvc,pods -n exercises
curl -H "Host: pingpong.exercises.172.21.0.3.sslip.io" http://localhost:8081/pingpong
curl -H "Host: log-output.local" http://localhost:8081/
```
