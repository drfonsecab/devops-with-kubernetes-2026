# Todo Backend Service

Microservicio backend REST del proyecto principal con persistencia en PostgreSQL (soporte de estado `done`), `CronJob` de Wikipedia, request logging estructurado hacia Loki/Grafana y health checks (`readinessProbe` / `livenessProbe`), desarrollado para **DevOps with Kubernetes 2026** en el namespace `project`.

## Endpoints y Validación
- `GET /healthz`: Verifica conectividad real con PostgreSQL (`SELECT 1`), inicializa/migra la tabla `todos` (`ALTER TABLE todos ADD COLUMN IF NOT EXISTS done BOOLEAN NOT NULL DEFAULT FALSE`) y responde `200 OK` o `500`.
- `GET <TODOS_ENDPOINT>` (`/todos`): Devuelve la lista de TODOs (`{"id", "content", "done"}`) ordenada por `id ASC` (`200 OK`).
- `POST <TODOS_ENDPOINT>` (`/todos`): Valida estrictamente `TODO_MAX_LENGTH` (`140`), inserta el nuevo TODO con `done=false` y devuelve `201 Created` (o `400 Bad Request` con log `WARNING` si excede el límite).
- `PUT <TODOS_ENDPOINT>/<id>` (`/todos/<id>`): Actualiza el campo `done` (acepta JSON `{"done": true/false}` o body vacío para marcar `done=true`). Devuelve `200 OK` con el JSON actualizado o `404 Not Found` si el `id` no existe.

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-backend:4.5 .
k3d image import todo-backend:4.5 -c k3s-default
```

## Despliegue y Verificación (Namespace `project`)
```bash
kubectl apply -f manifests/
curl http://localhost:8081/todos
curl -i -X PUT http://localhost:8081/todos/1
curl -i -X PUT http://localhost:8081/todos/9999   # 404 Not Found
```
