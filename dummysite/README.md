# DummySite — DIY CRD & Controller (Exercise 5.1)

Custom Resource Definition (`DummySite`) y controlador personalizado en Python desarrollado para **DevOps with Kubernetes 2026** (Chapter 6, Ejercicio **5.1**).

## Arquitectura
- **CRD (`manifests/resourcedefinition.yaml`):** Define `DummySite` (`stable.dwk/v1`, *Namespaced*, plural `dummysites`, `shortNames: [ds]`) con validación `openAPIV3Schema` para `spec.website_url` y columna `WEBSITE URL` en `kubectl get dummysites`.
- **RBAC (`manifests/serviceaccount.yaml`, `clusterrole.yaml`, `clusterrolebinding.yaml`):** Otorga al `ServiceAccount` `dummysite-controller-account` permisos para observar `dummysites.stable.dwk` y administrar `deployments`, `services`, `pods`, `configmaps` e `ingresses`.
- **Controlador (`controller/app.py`):**
  - Usa el cliente oficial `kubernetes` de Python (`load_incluster_config()`, `CustomObjectsApi`, `watch.Watch()`) en un bucle resiliente con reconexión automática ante expiraciones (`410 Gone`).
  - Ante cada `DummySite` (`ADDED` / `MODIFIED`), crea de forma idempotente en el mismo namespace los 3 recursos necesarios con **`ownerReferences`** apuntando al `DummySite` (garantizando limpieza automática por Kubernetes GC al eliminar el recurso):
    1. **`Deployment` (`dummysite-<name>`):** `initContainer` (`curlimages/curl:latest`) descarga el HTML de `spec.website_url` en un volumen `emptyDir` (`/html/index.html`, sin límite de 1 MiB de ConfigMap) y `nginx:alpine` sirve `/usr/share/nginx/html` en el puerto `80`.
    2. **`Service` (`dummysite-<name>-svc`):** `ClusterIP` en el puerto `80`.
    3. **`Ingress` (`dummysite-<name>-ingress`):** Enruta `host: <name>.dummysite.local` (path `/`) hacia `dummysite-<name>-svc:80` para evitar colisiones en Traefik (`localhost:8081`).

## Despliegue en 3 pasos (`k3d`)
```bash
# 0. Construir e importar la imagen del controlador en k3d
docker build -t dummysite-controller:5.1 ./controller
k3d image import dummysite-controller:5.1 -c k3s-default

# 1. Aplicar CRD y RBAC
kubectl apply -f manifests/resourcedefinition.yaml
kubectl apply -f manifests/serviceaccount.yaml
kubectl apply -f manifests/clusterrole.yaml
kubectl apply -f manifests/clusterrolebinding.yaml

# 2. Desplegar el controlador
kubectl apply -f manifests/deployment.yaml
kubectl rollout status deployment/dummysite-controller-dep -n default
kubectl logs deployment/dummysite-controller-dep -n default

# 3. Crear un DummySite de ejemplo (https://example.com/)
kubectl apply -f manifests/dummysite.yaml
```

## Verificación y Pruebas
```bash
# Listar DummySites y recursos generados (nota: el shortName "ds" también coincide con DaemonSet)
kubectl get dummysites,deploy,svc,ing,po -n default

# Probar cualquier DummySite mediante Host header en Traefik (puerto 8081)
curl -i -H "Host: example-site.dummysite.local" http://localhost:8081/

# Eliminar un DummySite (limpia automáticamente Deployment, Service, Ingress y Pod vía ownerReferences)
kubectl delete dummysite example-site -n default
```
