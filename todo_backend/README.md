# Todo Backend Service

Microservicio backend REST del proyecto principal con persistencia en PostgreSQL, `CronJob` de Wikipedia, request logging estructurado hacia Loki/Grafana y health checks (`readinessProbe` / `livenessProbe`), desarrollado para **DevOps with Kubernetes 2026** en el namespace `project`.

## Endpoints y Validación
- `GET /healthz`: Verifica conectividad real con PostgreSQL (`SELECT 1`) e inicializa la tabla `todos` de forma perezosa. Responde `200 OK` (`{"status": "ok"}`) o `500 Internal Server Error` (`{"status": "unhealthy"}`).
- `GET <TODOS_ENDPOINT>` (`/todos`): Devuelve la lista de TODOs en PostgreSQL ordenada por `id ASC` (`200 OK`).
- `POST <TODOS_ENDPOINT>` (`/todos`): Valida estrictamente el límite `TODO_MAX_LENGTH` (`140`). Rechaza mensajes vacíos o >140 caracteres con `400 Bad Request` y emite un log `WARNING` capturado por Alloy/Loki.

## Probes en `manifests/deployment.yaml`
- **`readinessProbe`**: `httpGet` a `/healthz:3000` (`initialDelaySeconds: 5`, `periodSeconds: 5`).
- **`livenessProbe`**: `httpGet` a `/healthz:3000` (`initialDelaySeconds: 15`, `periodSeconds: 10`, `failureThreshold: 3`).

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-backend:4.2 .
k3d image import todo-backend:4.2 -c k3s-default
```

## Despliegue y Verificación (Namespace `project`)
```bash
kubectl apply -f manifests/
kubectl get all,sts,pvc,cm,secret,cronjob -n project
kubectl logs deployment/todo-backend-dep -n project
```
