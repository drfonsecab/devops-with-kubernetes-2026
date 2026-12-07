# Log Output Application (Gateway API + Envoy Gateway & GitOps)

Aplicación multi-contenedor (`log-writer` y `log-reader`) desplegada en el namespace `exercises` para el curso **DevOps with Kubernetes 2026**, migrada a **Kubernetes Gateway API con Envoy Gateway** (Ejercicio **3.3**) y compatible con **GitOps (ArgoCD + Kustomize + GitHub Actions)** (Ejercicio 4.7).

## Enrutamiento con Gateway API (Ejercicio 3.3)
En lugar de `Ingress`, `log_output` se expone mediante **Envoy Gateway** en `k3d` (clúster `gateway-api` sin Traefik):
- **`manifests/gatewayclass.yaml`**: `GatewayClass` `eg` (`controllerName: gateway.envoyproxy.io/gatewayclass-controller`).
- **`manifests/gateway.yaml`**: `Gateway` `exercises-gateway` en el namespace `exercises` (puerto `80`, protocolo `HTTP`, `allowedRoutes.kinds: [HTTPRoute]`).
- **`manifests/httproute.yaml`**: `HTTPRoute` `log-output-route` enlazado a `exercises-gateway`, enrutando `PathPrefix: /` hacia `log-output-svc:80`.
- **`manifests/service.yaml`**: `Service` `ClusterIP` en el puerto `80` (`targetPort: 3000`); `log-reader` consulta `http://ping-pong-svc/pings`.

## Despliegue y Validación (`k3d` + Envoy Gateway)
```bash
# 1. Instalar Envoy Gateway y registrar GatewayClass eg
kubectl apply --server-side -f https://github.com/envoyproxy/gateway/releases/latest/download/install.yaml
kubectl -n envoy-gateway-system rollout status deployment/envoy-gateway --timeout=180s
kubectl apply -f manifests/gatewayclass.yaml

# 2. Aplicar manifiestos de log_output (Kustomize)
kubectl apply -f manifests/namespace.yaml
kubectl apply -k manifests/

# 3. Verificar Gateway, HTTPRoute y probar en localhost:8081
kubectl get gatewayclass,gateway,httproute,po -n exercises
curl -i http://localhost:8081/
```

## Flujo GitOps (Ejercicio 4.7)
- Cualquier push a `main` en `log_output/reader/**` o `log_output/writer/**` dispara `.github/workflows/log-output-gitops.yaml`, que construye y sube `dwk-log-writer:<GITHUB_SHA>` y `dwk-log-reader:<GITHUB_SHA>` y actualiza `manifests/kustomization.yaml`.
