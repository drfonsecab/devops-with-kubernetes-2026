# Log Output Application

Aplicación multi-contenedor (`log-writer` y `log-reader`) desarrollada para el curso **DevOps with Kubernetes 2026**, desplegada en el namespace `exercises`.

## Funcionamiento
- **`log-writer`**: Genera un identificador único (`UUIDv4`) al iniciar y cada 5 segundos escribe `<ISO-8601-UTC>: <UUID>` en un volumen compartido `emptyDir` (`/usr/src/app/files/log.txt`).
- **`log-reader`**: Servidor HTTP que lee:
  - El archivo montado desde el `ConfigMap` `log-output-config` (`/etc/config/information.txt`).
  - La variable de entorno `MESSAGE` inyectada desde `log-output-config`.
  - El archivo de estado compartido (`LOG_FILE_PATH`).
  - El contador de pings consultando internamente a `PING_PONG_URL` (`http://ping-pong-svc:2345/pings` dentro del namespace `exercises`).

Salida esperada en `GET /`:
```text
file content: this text is from file
env variable: MESSAGE=hello world
2026-12-06T21:44:14.608Z: 74d00d43-deec-476f-90a9-61775abffcfa.
Ping / Pongs: 3
```

## Configuración (`ConfigMap: log-output-config`)
Definido en `manifests/configmap.yaml`:
- `MESSAGE`: `"hello world"` (inyectada vía `configMapKeyRef`).
- `information.txt`: `"this text is from file"` (montado en `/etc/config/information.txt` en modo `readOnly: true`).

## Construcción e Importación de Imágenes (k3d)
```bash
docker build -t log-writer:1.10 ./writer
docker build -t log-reader:2.5 ./reader
k3d image import log-writer:1.10 log-reader:2.5 -c k3s-default
```

## Despliegue en Kubernetes (Namespace `exercises`)

### 1. Crear el namespace `exercises`
```bash
kubectl apply -f manifests/namespace.yaml
```

### 2. Aplicar manifiestos (ConfigMap, Deployment, Service e Ingress compartido)
```bash
kubectl apply -f manifests/
```

### 3. Verificar recursos y logs en el namespace `exercises`
```bash
kubectl get all,cm,ing -n exercises
kubectl logs -f -l app=log-output -c log-writer -n exercises
kubectl logs -f -l app=log-output -c log-reader -n exercises
```

### 4. Probar endpoints vía Ingress
```bash
curl http://localhost:8081/
curl http://localhost:8081/pingpong
```
