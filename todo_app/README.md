# Todo App - Course Project (Frontend)

Aplicación web frontend del proyecto principal desarrollada para **DevOps with Kubernetes 2026**, desplegada en el namespace `project`.

## Funcionamiento
- Servidor HTTP en Python que escucha en el puerto `PORT` (`3000`).
- Descarga y almacena en caché durante 10 minutos una imagen diaria desde `https://picsum.photos/1200` en `/usr/src/app/files/image.jpg`, respaldada por el `PersistentVolume` (`todo-pv`, *cluster-scoped*) y el `PersistentVolumeClaim` (`todo-pvc` en el namespace `project`).
- Consulta internamente al microservicio `todo-backend` en `http://todo-backend-svc:2345/todos` (dentro del namespace `project`) para renderizar dinámicamente la lista de tareas y permitir la creación de nuevos TODOs.

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t todo-app:2.2 .
k3d image import todo-app:2.2 -c k3s-default
```

## Despliegue en Kubernetes (Namespace `project`)

### 1. Preparar directorio de persistencia en el nodo y crear el namespace `project`
```bash
docker exec k3d-k3s-default-agent-0 mkdir -p /tmp/kube-todo
kubectl apply -f manifests/namespace.yaml
# O de forma imperativa:
# kubectl create namespace project
```

### 2. Aplicar manifiestos (StorageClass, PV, PVC, Deployment, Service e Ingress)
```bash
kubectl apply -f manifests/
```

### 3. Monitorear recursos y logs en el namespace `project`
```bash
kubectl get all,ing,pvc -n project
kubectl get pv
kubectl logs -f -l app=todo-app -n project
```

### 4. Probar aplicación vía Ingress
```bash
curl http://localhost:8081/
curl -I http://localhost:8081/image.jpg
```
