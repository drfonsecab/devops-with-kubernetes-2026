# Todo Backend Service

Microservicio backend REST del proyecto principal desarrollado para **DevOps with Kubernetes 2026**, desplegado en el namespace `project` y configurado completamente mediante `ConfigMap`.

## Endpoints
- `GET <TODOS_ENDPOINT>` (`/todos`): Devuelve la lista actual de TODOs en formato JSON (`200 OK`).
- `POST <TODOS_ENDPOINT>` (`/todos`): Valida que la tarea no exceda `TODO_MAX_LENGTH` caracteres, la almacena en memoria y responde `201 Created` (acepta payloads `application/json` y `application/x-www-form-urlencoded`).

## Configuración (`ConfigMap: todo-backend-config`)
Definido en `manifests/configmap.yaml` e inyectado vía `envFrom.configMapRef`:

| Variable | Valor en `todo-backend-config` | Descripción |
| :--- | :--- | :--- |
| `PORT` | `3000` | Puerto de escucha del servidor HTTP |
| `TODOS_ENDPOINT` | `/todos` | Ruta base de la API REST de TODOs |
| `TODO_MAX_LENGTH` | `140` | Límite máximo de caracteres por TODO |

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-backend:2.6 .
k3d image import todo-backend:2.6 -c k3s-default
```

## Despliegue en Kubernetes (Namespace `project`)

### 1. Asegurar que exista el namespace `project`
```bash
kubectl create namespace project --dry-run=client -o yaml | kubectl apply -f -
```

### 2. Aplicar manifiestos (ConfigMap, Deployment, Service e Ingress `/todos`)
```bash
kubectl apply -f manifests/
```

### 3. Monitorear recursos y logs en el namespace `project`
```bash
kubectl get all,cm,ing -n project
kubectl logs -f -l app=todo-backend -n project
```

### 4. Probar endpoints vía Ingress
```bash
curl http://localhost:8081/todos
curl -X POST http://localhost:8081/todos --data "todo=Configured via ConfigMap"
```
