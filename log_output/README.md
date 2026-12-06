# Log Output Application

Aplicación multi-contenedor (`log-writer` y `log-reader`) con `ConfigMap` y `readinessProbe` desarrollada para el curso **DevOps with Kubernetes 2026**, desplegada en el namespace `exercises`.

## Funcionamiento
- **`log-writer`**: Genera un `UUIDv4` al iniciar y escribe `<ISO-8601-UTC>: <UUID>` cada 5 segundos en el volumen compartido `emptyDir` (`/usr/src/app/files/log.txt`).
- **`log-reader`**:
  - `GET /healthz`: Verifica conectividad hacia `PING_PONG_URL` (`http://ping-pong-svc:2345/pings`, timeout 2s). Devuelve `200 OK` solo si `ping-pong` responde `200`; de lo contrario devuelve `500`.
  - `GET /`: Muestra el archivo montado del `ConfigMap`, la variable `MESSAGE`, el último timestamp/UUID y el contador `Ping / Pongs: <count>`.

## Probes y Manifiestos (Namespace `exercises`)
- **`manifests/configmap.yaml`**: `log-output-config` (`MESSAGE` + `information.txt`).
- **`manifests/deployment.yaml`**: Define `readinessProbe` (`httpGet` `/healthz:3000`, `initialDelaySeconds: 5`, `periodSeconds: 5`) en `log-reader` únicamente. Cuando `ping-pong` no está listo (ej. sin BD), el pod pasa a `1/2 Running` y recupera automáticamente a `2/2 Running` cuando `ping-pong` vuelve a estar listo.

## Construcción e Importación de Imágenes (k3d)
```bash
docker build -t log-writer:1.10 ./writer
docker build -t log-reader:4.1 ./reader
k3d image import log-writer:1.10 log-reader:4.1 -c k3s-default
```

## Despliegue y Verificación (Namespace `exercises`)
```bash
kubectl apply -f manifests/
kubectl get po,svc,ing -n exercises
curl http://localhost:8081/
curl http://localhost:8081/pingpong
```
