# Todo Backend Service

Microservicio backend REST del proyecto principal con persistencia en PostgreSQL, generación periódica de tareas desde Wikipedia y request logging estructurado hacia Loki/Grafana, desarrollado para **DevOps with Kubernetes 2026** en el namespace `project`.

## Endpoints y Validación
- `GET <TODOS_ENDPOINT>` (`/todos`): Consulta la tabla `todos` en PostgreSQL ordenada por `id ASC` y devuelve la lista en formato JSON (`200 OK`).
- `POST <TODOS_ENDPOINT>` (`/todos`):
  - Valida estrictamente que el contenido no esté vacío y no exceda `TODO_MAX_LENGTH` (`140`) caracteres.
  - Si supera los 140 caracteres (o está vacío), **bloquea** la petición devolviendo HTTP `400 Bad Request` con payload JSON (`{"error": "...", "length": N, "max_length": 140}`) sin insertar en PostgreSQL y emite un log `WARNING` hacia `stdout`:
    ```text
    2026-12-06 22:26:45,129 WARNING REQUEST method=POST path=/todos status=400 Rejected todo (length=171 > max=140): "<contenido>"
    ```
  - Si es válido, inserta en PostgreSQL, emite un log `INFO` con el `id` y contenido guardado, y responde `201 Created`.

## Arquitectura y Configuración (Namespace `project`)
- **`manifests/todo-db-secret.yaml`**: `Secret` (`todo-db-secret`) con `POSTGRES_USER` y `POSTGRES_PASSWORD`.
- **`manifests/configmap.yaml`**: `ConfigMap` (`todo-backend-config`) con:

| Variable | Valor en `todo-backend-config` | Descripción |
| :--- | :--- | :--- |
| `PORT` | `3000` | Puerto de escucha del servidor HTTP |
| `TODOS_ENDPOINT` | `/todos` | Ruta base de la API REST de TODOs |
| `TODO_MAX_LENGTH` | `140` | Límite máximo de caracteres por TODO |
| `POSTGRES_HOST` | `todo-postgres-svc` | Servicio headless de PostgreSQL en `project` |
| `POSTGRES_PORT` | `5432` | Puerto de PostgreSQL |
| `POSTGRES_DB` | `todos` | Nombre de la base de datos |
| `WIKI_RANDOM_URL` | `https://en.wikipedia.org/wiki/Special:Random` | Endpoint aleatorio de Wikipedia usado por el CronJob |

- **`manifests/postgres-statefulset.yaml`**: Headless `Service` (`todo-postgres-svc`) y `StatefulSet` (`todo-postgres-stset`, `postgres:16-alpine`, `storageClassName: local-path`, `100Mi`).
- **`manifests/cronjob.yaml`**: `CronJob` (`wiki-todo-cronjob`, `schedule: "0 * * * *"`) que crea un TODO `Read <URL>` cada hora desde Wikipedia.

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-backend:2.10 .
k3d image import todo-backend:2.10 -c k3s-default
```

## Despliegue y Pruebas de Validación / Monitoreo
```bash
kubectl apply -f manifests/
kubectl rollout status deployment/todo-backend-dep -n project

# Todo válido (HTTP 201)
curl -i -X POST http://localhost:8081/todos --data-urlencode "todo=Monitor logs in Grafana Loki"

# Todo > 140 caracteres (HTTP 400 bloqueado y registrado en logs)
curl -i -X POST http://localhost:8081/todos --data-urlencode "todo=$(python -c 'print(\"A\"*150)')"

# Revisar logs en Kubernetes
kubectl logs deployment/todo-backend-dep -n project
```

En Grafana (`kubectl port-forward --namespace monitoring svc/grafana 3000:80` -> Explore -> Datasource **Loki**):
- `{namespace="project"}`
- `{namespace="project"} |= "Rejected"`
