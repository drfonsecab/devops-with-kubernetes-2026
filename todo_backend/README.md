# Todo Backend Service

Microservicio backend REST del proyecto principal con persistencia en PostgreSQL desarrollado para **DevOps with Kubernetes 2026**, desplegado en el namespace `project`.

## Endpoints
- `GET <TODOS_ENDPOINT>` (`/todos`): Consulta la tabla `todos` en PostgreSQL ordenada por `id ASC` y devuelve la lista en formato JSON (`200 OK`).
- `POST <TODOS_ENDPOINT>` (`/todos`): Valida que la tarea no exceda `TODO_MAX_LENGTH` caracteres, la inserta en PostgreSQL y responde `201 Created` (acepta payloads `application/json` y `application/x-www-form-urlencoded`).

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

- **`manifests/postgres-statefulset.yaml`**: Headless `Service` (`todo-postgres-svc`, `clusterIP: None`) y `StatefulSet` (`todo-postgres-stset`, `postgres:16-alpine`, `replicas: 1`) con `volumeClaimTemplates` usando `storageClassName: local-path` (`100Mi`) y `PGDATA=/var/lib/postgresql/data/pgdata`.

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-backend:2.8 .
k3d image import todo-backend:2.8 -c k3s-default
```

## Despliegue y Verificación (Namespace `project`)
```bash
kubectl apply -f manifests/
kubectl get all,sts,pvc,cm,secret -n project
kubectl logs -f -l app=todo-backend -n project

# Probar persistencia en PostgreSQL
curl -X POST http://localhost:8081/todos --data "todo=Persist todos in PostgreSQL"
kubectl delete pod -l app=todo-backend -n project
curl http://localhost:8081/todos
```
