# Ping-Pong Application

Aplicación contadora de peticiones HTTP con persistencia en PostgreSQL desarrollada para el curso **DevOps with Kubernetes 2026**, desplegada en el namespace `exercises`.

## Funcionamiento
- Al iniciar, inicializa automáticamente la tabla `counter (id INT PRIMARY KEY, count INT NOT NULL)` en PostgreSQL con mecanismo de reintento.
- `GET /pingpong`: Incrementa de forma atómica el contador en PostgreSQL (`UPDATE counter SET count = count + 1 WHERE id = 1 RETURNING count`) y responde en texto plano `pong <count>`.
- `GET /pings`: Consulta y devuelve el valor actual del contador desde PostgreSQL (consumido internamente por `log_output` en `http://ping-pong-svc:2345/pings`).

## Arquitectura y Manifiestos (Namespace `exercises`)
- **`manifests/postgres-secret.yaml`**: `Secret` (`postgres-secret`) con `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB`.
- **`manifests/configmap.yaml`**: `ConfigMap` (`ping-pong-config`) con `PORT`, `POSTGRES_HOST` (`ping-pong-postgres-svc`) y `POSTGRES_PORT` (`5432`).
- **`manifests/postgres-statefulset.yaml`**: Headless `Service` (`ping-pong-postgres-svc`, `clusterIP: None`) y `StatefulSet` (`ping-pong-postgres-stset`, `postgres:16-alpine`, `replicas: 1`) con `volumeClaimTemplates` usando `storageClassName: local-path` (`100Mi`) y `PGDATA=/var/lib/postgresql/data/pgdata`.
- **`manifests/deployment.yaml`** y **`manifests/service.yaml`**: Despliegue de `ping-pong:2.7` inyectando variables vía `envFrom` (`configMapRef` + `secretRef`).

## Construcción e Importación de Imagen (k3d)
```bash
docker build -t ping-pong:2.7 .
k3d image import ping-pong:2.7 -c k3s-default
```

## Despliegue y Verificación (Namespace `exercises`)
```bash
kubectl apply -f manifests/
kubectl get all,sts,pvc,cm,secret -n exercises

# Verificar conectividad a PostgreSQL
kubectl exec ping-pong-postgres-stset-0 -n exercises -- psql -U postgres -d pingpong -c "SELECT * FROM counter;"

# Probar persistencia tras reinicio de pods
curl http://localhost:8081/pingpong
kubectl delete pod -l app=ping-pong -n exercises
kubectl delete pod ping-pong-postgres-stset-0 -n exercises
curl http://localhost:8081/pingpong
```
