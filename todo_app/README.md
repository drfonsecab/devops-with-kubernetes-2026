# Todo App - Course Project (Frontend)

Aplicación web frontend del proyecto principal desarrollada para **DevOps with Kubernetes 2026**, desplegada en el namespace `project` con configuración vía `ConfigMap`, `readinessProbe`/`livenessProbe`, botón **"Break app"** y listas separadas **Todo** / **Done**.

## Funcionamiento
- Lee toda su configuración desde `todo-app-config` (`ConfigMap`), incluyendo `TODOS_ENDPOINT`, `TODO_BACKEND_URL` y `TODO_BACKEND_HEALTH_URL`.
- En `GET /` muestra la imagen persistente (`/image.jpg`), el formulario de creación y dos secciones separadas:
  - **Todo** (`done == false`): cada tarea incluye un botón **"Mark as done"** que dispara `PUT <TODOS_ENDPOINT>/<id>` (`{"done": true}`) vía `fetch` y recarga la vista.
  - **Done** (`done == true`): muestra las tareas ya completadas.
- Incluye `/healthz` y `POST /break` (botón **"Break app"**) para validar la auto-recuperación por `livenessProbe`.

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-app:4.5 .
k3d image import todo-app:4.5 -c k3s-default
```

## Despliegue y Verificación (Namespace `project`)
```bash
kubectl apply -f manifests/
kubectl get po,svc,ing -n project
curl http://localhost:8081/
```
