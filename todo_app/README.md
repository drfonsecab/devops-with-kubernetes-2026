# Todo App - Course Project (Frontend)

Aplicación web frontend del proyecto principal desarrollada para **DevOps with Kubernetes 2026**, desplegada en el namespace `project` con configuración vía `ConfigMap`, `readinessProbe`, `livenessProbe` y botón **"Break app"** para probar la auto-recuperación.

## Funcionamiento y Health Checks
- Lee toda su configuración desde `todo-app-config` (`ConfigMap`), incluyendo `TODO_BACKEND_URL` y `TODO_BACKEND_HEALTH_URL`.
- `GET /healthz`: Verifica que el estado interno `is_healthy` sea verdadero y que `todo-backend` responda `200` en `TODO_BACKEND_HEALTH_URL`. Devuelve `200 OK` (`{"status": "ok"}`) o `500 Internal Server Error` (`{"status": "unhealthy"}`).
- `POST /break`: Marca la aplicación como rota en memoria (`is_healthy = False`), haciendo que `GET /` y `GET /healthz` respondan HTTP `500` hasta que la `livenessProbe` de Kubernetes reinicie automáticamente el contenedor.
- En la interfaz web (`GET /`) incluye el botón **"Break app"** conectado a `POST /break`.

## Probes en `manifests/deployment.yaml`
- **`readinessProbe`**: `httpGet` a `/healthz:3000` (`initialDelaySeconds: 5`, `periodSeconds: 5`, `failureThreshold: 1`).
- **`livenessProbe`**: `httpGet` a `/healthz:3000` (`initialDelaySeconds: 10`, `periodSeconds: 5`, `failureThreshold: 3`).

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-app:4.2 .
k3d image import todo-app:4.2 -c k3s-default
```

## Despliegue y Prueba de Auto-recuperación (Namespace `project`)
```bash
kubectl apply -f manifests/
kubectl get po -n project

# Romper la aplicación y observar la auto-recuperación
curl -i -X POST http://localhost:8081/break
curl -i http://localhost:8081/healthz    # HTTP 500
kubectl get po -n project                # 0/1 Running (RESTARTS: 0)
# Esperar ~25-45s a que livenessProbe reinicie el contenedor:
kubectl get po -n project                # 1/1 Running (RESTARTS: 1)
curl -i http://localhost:8081/           # HTTP 200 OK con los todos intactos
```
