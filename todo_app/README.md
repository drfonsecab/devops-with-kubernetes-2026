# Todo App - Course Project (Frontend)

Aplicación web frontend del proyecto principal desarrollada para **DevOps with Kubernetes 2026**, desplegada en el namespace `project` y configurada completamente mediante `ConfigMap`.

## Funcionamiento
- Lee toda su configuración exclusivamente desde variables de entorno (sin puertos, URLs, rutas ni límites hardcodeados).
- Descarga y almacena en caché una imagen aleatoria desde `IMAGE_URL` en `IMAGE_DIR/IMAGE_FILENAME` durante `IMAGE_CACHE_SECONDS` segundos, respaldada por el `PersistentVolume` (`todo-pv`, *cluster-scoped*) y el `PersistentVolumeClaim` (`todo-pvc` en el namespace `project`).
- Consulta internamente al microservicio `todo-backend` usando `TODO_BACKEND_URL` e inyecta dinámicamente `IMAGE_ENDPOINT`, `TODOS_ENDPOINT` y `TODO_MAX_LENGTH` en la plantilla HTML.

## Configuración (`ConfigMap: todo-app-config`)
Definido en `manifests/configmap.yaml` e inyectado vía `envFrom.configMapRef`:

| Variable | Valor en `todo-app-config` | Descripción |
| :--- | :--- | :--- |
| `PORT` | `3000` | Puerto de escucha del servidor HTTP |
| `TODO_BACKEND_URL` | `http://todo-backend-svc:2345/todos` | URL interna del microservicio `todo-backend` |
| `TODOS_ENDPOINT` | `/todos` | Ruta del formulario HTML para crear TODOs |
| `IMAGE_URL` | `https://picsum.photos/1200` | URL origen para descargar la imagen diaria |
| `IMAGE_DIR` | `/usr/src/app/files` | Directorio montado del volumen persistente |
| `IMAGE_FILENAME` | `image.jpg` | Nombre del archivo de imagen en caché |
| `IMAGE_ENDPOINT` | `/image.jpg` | Ruta HTTP desde donde se sirve la imagen |
| `IMAGE_CACHE_SECONDS` | `600` | TTL de caché de la imagen en segundos (10 min) |
| `TODO_MAX_LENGTH` | `140` | Longitud máxima permitida en el input HTML |

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-app:2.6 .
k3d image import todo-app:2.6 -c k3s-default
```

## Despliegue en Kubernetes (Namespace `project`)

### 1. Preparar directorio de persistencia y crear el namespace `project`
```bash
docker exec k3d-k3s-default-agent-0 mkdir -p /tmp/kube-todo
kubectl apply -f manifests/namespace.yaml
```

### 2. Aplicar manifiestos (ConfigMap, PV/PVC, Deployment, Service e Ingress)
```bash
kubectl apply -f manifests/
```

### 3. Monitorear recursos y logs en el namespace `project`
```bash
kubectl get all,cm,ing,pvc -n project
kubectl logs -f -l app=todo-app -n project
```

### 4. Probar aplicación vía Ingress
```bash
curl http://localhost:8081/
curl -I http://localhost:8081/image.jpg
```
