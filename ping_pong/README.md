# Ping-Pong Application

Aplicación contadora de peticiones HTTP con persistencia en PostgreSQL y `readinessProbe` desarrollada para el curso **DevOps with Kubernetes 2026**, desplegada en el namespace `exercises`.

## Funcionamiento
- Arranca de forma no bloqueante (sin `CrashLoopBackOff` si PostgreSQL aún no está disponible) e inicializa la tabla `counter (id INT PRIMARY KEY, count INT NOT NULL)` de forma perezosa.
- `GET /healthz`: Ejecuta `SELECT 1` contra PostgreSQL. Devuelve `200 OK` (`{"status": "ok"}`) solo cuando la BD responde y `500 Internal Server Error` (`{"status": "unhealthy"}`) si no hay conexión.
- `GET /pingpong`: Incrementa de forma atómica el contador en PostgreSQL y responde `pong <count>`.
- `GET /pings`: Lee y devuelve el contador actual desde PostgreSQL (consumido por `log_output`).

## Probes y Manifiestos (Namespace `exercises`)
- **`readinessProbe`** en `manifests/deployment.yaml`: `httpGet` a `/healthz` en el puerto `3000` (`initialDelaySeconds: 5`, `periodSeconds: 5`). Sin PostgreSQL, el pod pasa automáticamente a `0/1 Running` con `0` reinicios y vuelve a `1/1 Running` al restaurar la BD.

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t ping-pong:4.1 .
k3d image import ping-pong:4.1 -c k3s-default
```

## Despliegue y Prueba de Readiness (Namespace `exercises`)
```bash
kubectl apply -f manifests/
kubectl get po -n exercises

# Prueba sin BD -> con BD
kubectl delete statefulset ping-pong-postgres-stset -n exercises
kubectl get po -n exercises   # ping-pong-dep: 0/1 Running, log-output-dep: 1/2 Running

kubectl apply -f manifests/postgres-statefulset.yaml
kubectl get po -n exercises   # ping-pong-dep: 1/1 Running, log-output-dep: 2/2 Running
```
