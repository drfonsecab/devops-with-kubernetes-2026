# Todo Backend Service

Microservicio backend REST del proyecto principal con persistencia en PostgreSQL (`done`), publicación de eventos en **NATS**, `CronJob` de Wikipedia, request logging estructurado hacia Loki/Grafana y health checks (`readinessProbe` / `livenessProbe`), desarrollado para **DevOps with Kubernetes 2026** en el namespace `project`.

## Endpoints y Publicación de Eventos en NATS
- `GET /healthz`: Verifica conectividad con PostgreSQL (`SELECT 1`), inicializa/migra la tabla `todos` y responde `200 OK` o `500`.
- `GET <TODOS_ENDPOINT>` (`/todos`): Devuelve la lista de TODOs (`{"id", "content", "done"}`) ordenada por `id ASC` (`200 OK`).
- `POST <TODOS_ENDPOINT>` (`/todos`): Valida `TODO_MAX_LENGTH` (`140`), inserta en PostgreSQL y publica `{"event": "created", "todo": ...}` en NATS (`NATS_SUBJECT`).
- `PUT <TODOS_ENDPOINT>/<id>` (`/todos/<id>`): Actualiza el estado `done` en PostgreSQL y publica `{"event": "updated", "todo": ...}` en NATS (`NATS_SUBJECT`).
- **Tolerancia a fallos:** Si NATS no está disponible temporalmente, se registra un `WARNING` sin hacer fallar el `POST` ni el `PUT`.

## Configuración NATS (`ConfigMap: todo-backend-config`)
- `NATS_URL`: `nats://my-nats.nats.svc.cluster.local:4222`
- `NATS_SUBJECT`: `todos.events`

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-backend:4.6 .
k3d image import todo-backend:4.6 -c k3s-default
```

## Despliegue y Verificación (Namespace `project`)
```bash
kubectl apply -f manifests/
curl -X POST http://localhost:8081/todos --data-urlencode "todo=Test NATS event"
curl -X PUT http://localhost:8081/todos/1
kubectl logs deployment/todo-backend-dep -n project
```
