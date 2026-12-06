# Log Output Application

Aplicación multi-contenedor (`log-writer` y `log-reader`) desarrollada para el curso **DevOps with Kubernetes 2026**, desplegada en el namespace `exercises`.

## Funcionamiento
- **`log-writer`**: Genera un identificador único (`UUIDv4`) al iniciar y cada 5 segundos escribe `<ISO-8601-UTC>: <UUID>` en un volumen compartido `emptyDir` (`/usr/src/app/files/log.txt`).
- **`log-reader`**: Servidor HTTP en el puerto `3000` que lee el archivo compartido y consulta internamente por HTTP a `http://ping-pong-svc:2345/pings` (dentro del mismo namespace `exercises`) para devolver:
  ```text
  2026-12-06T21:33:14.259Z: e200d9aa-4a9d-404f-bcf1-06e5b725833c.
  Ping / Pongs: 2
  ```

## Construcción e Importación de Imágenes (k3d)
```bash
docker build -t log-writer:1.10 ./writer
docker build -t log-reader:2.1 ./reader
k3d image import log-writer:1.10 log-reader:2.1 -c k3s-default
```

## Despliegue en Kubernetes (Namespace `exercises`)

### 1. Crear el namespace `exercises`
```bash
kubectl apply -f manifests/namespace.yaml
# O de forma imperativa:
# kubectl create namespace exercises
```

### 2. Aplicar manifiestos (Deployment, Service e Ingress compartido)
```bash
kubectl apply -f manifests/
```

### 3. Verificar recursos y logs en el namespace `exercises`
```bash
kubectl get all,ing -n exercises
kubectl logs -f -l app=log-output -c log-writer -n exercises
kubectl logs -f -l app=log-output -c log-reader -n exercises
```

### 4. Probar endpoints vía Ingress
```bash
curl http://localhost:8081/
curl http://localhost:8081/pingpong
```
