# Ping-Pong Application

Aplicación contadora de peticiones HTTP desarrollada para el curso **DevOps with Kubernetes 2026**, desplegada en el namespace `exercises`.

## Funcionamiento
- Mantiene un contador de solicitudes en memoria que inicia en `0`.
- `GET /pingpong`: Responde en texto plano `pong <contador>` e incrementa el contador en `1`.
- `GET /pings`: Devuelve el valor actual del contador sin incrementarlo (consumido internamente por `log-output` a través de `http://ping-pong-svc:2345/pings` dentro del namespace `exercises`).

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t ping-pong:2.1 .
k3d image import ping-pong:2.1 -c k3s-default
```

## Despliegue en Kubernetes (Namespace `exercises`)

### 1. Asegurar que exista el namespace `exercises`
```bash
kubectl create namespace exercises --dry-run=client -o yaml | kubectl apply -f -
```

### 2. Aplicar manifiestos (Deployment y Service)
```bash
kubectl apply -f manifests/
```

### 3. Verificar recursos y logs en el namespace `exercises`
```bash
kubectl get all,ing -n exercises
kubectl logs -f -l app=ping-pong -n exercises
```

### 4. Probar endpoint vía Ingress (compartido con `log_output`)
```bash
curl http://localhost:8081/pingpong
```
