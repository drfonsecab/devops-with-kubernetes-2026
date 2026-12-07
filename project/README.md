# Project GitOps — Staging & Production (ArgoCD + Kustomize + GitHub Actions)

Configuración **GitOps** multi-entorno para el proyecto completo (`todo_app`, `todo_backend`, `broadcaster`, PostgreSQL `StatefulSet` y `CronJob` de Wikipedia) con **Kustomize** (`base` + `overlays/staging` + `overlays/production`) y **ArgoCD** (Ejercicio 4.9).

## Arquitectura Multi-Entorno (Kustomize Overlays)
- **`base/`**: Manifiestos comunes sin `namespace:` fijo, usando almacenamiento dinámico (`storageClassName: local-path`) para `todo-pvc` y `todo-postgres-stset`, y placeholders `PROJECT/TODO_APP`, `PROJECT/TODO_BACKEND` y `PROJECT/BROADCASTER`.
- **`overlays/staging/`** (`namespace: staging`):
  - Ingresses parcheados con `host: staging.local` para evitar colisiones en Traefik (`localhost:8081`).
  - `broadcaster-config` parcheado con `BROADCAST_ENABLED: "false"` (modo **log-only**, registra el payload sin enviar peticiones HTTP externas), `NATS_SUBJECT: "todos.events.staging"` y `NATS_QUEUE_GROUP: "broadcaster-staging-queue"`.
  - `broadcaster-dep` ajustado a 2 réplicas para optimizar recursos locales.
  - **Sin** `CronJob` de respaldo de base de datos.
- **`overlays/production/`** (`namespace: production`):
  - Ingresses parcheados con `host: production.local`.
  - `broadcaster-config` con `BROADCAST_ENABLED: "true"` (envío HTTP activo hacia `EXTERNAL_URL`), `NATS_SUBJECT: "todos.events.production"` y `NATS_QUEUE_GROUP: "broadcaster-production-queue"`, heredando las 6 réplicas base.
  - Incluye **`db-backup-cronjob.yaml`** (exclusivo de `production`): `PVC` dinámico (`todo-db-backup-pvc`) + `CronJob` diario (`0 2 * * *`) con `postgres:16-alpine` que ejecuta `pg_dump` contra `todo-postgres-svc`.
- **Secretos fuera de ArgoCD:** `todo-db-secret` NO forma parte de `base/` ni de `overlays/`; se aplica manualmente en `staging` y `production` para evitar exponer credenciales en Git o perderlas por `prune: true`.

## Pipelines GitOps (GitHub Actions + ArgoCD)
- **Staging (`.github/workflows/project-staging.yaml`):**
  - Se dispara en cada push a `main` que modifique `todo_app/**`, `todo_backend/**` o `broadcaster/**` (excluyendo `README.md`).
  - Construye y publica `dwk-todo-app:<GITHUB_SHA>`, `dwk-todo-backend:<GITHUB_SHA>` y `dwk-broadcaster:<GITHUB_SHA>` en Docker Hub y actualiza `project/overlays/staging/kustomization.yaml`.
  - Sincronizado automáticamente por `../argocd/project-staging-app.yaml` (`prune: true`, `selfHeal: true`).
- **Production (`.github/workflows/project-production.yaml`):**
  - Se dispara ante cada push de tag con prefijo `v*` (ej. `v1.0.0`, evitando colisiones con tags académicos `4.9`/`4.10`).
  - Construye y publica las 3 imágenes etiquetadas con `<TAG>` (`$GITHUB_REF_NAME`), hace checkout explícito de `main` (evitando *detached HEAD*) y actualiza `project/overlays/production/kustomization.yaml`.
  - Sincronizado automáticamente por `../argocd/project-production-app.yaml` (`prune: true`, `selfHeal: true`).

## Despliegue y Validación Local (`k3d`)
```bash
# 1. Crear namespaces y aplicar secretos fuera de ArgoCD
kubectl create namespace staging
kubectl create namespace production
kubectl create secret generic todo-db-secret -n staging \
  --from-literal=POSTGRES_USER=postgres --from-literal=POSTGRES_PASSWORD=todo-dev-password
kubectl create secret generic todo-db-secret -n production \
  --from-literal=POSTGRES_USER=postgres --from-literal=POSTGRES_PASSWORD=todo-dev-password

# 2. Validar overlays localmente
kubectl kustomize overlays/staging
kubectl kustomize overlays/production

# 3. Registrar aplicaciones en ArgoCD
kubectl apply -f ../argocd/project-staging-app.yaml
kubectl apply -f ../argocd/project-production-app.yaml
kubectl get applications -n argocd

# 4. Probar ambos entornos vía Host header (Traefik en puerto 8081)
curl -H "Host: staging.local" http://localhost:8081/todos
curl -H "Host: production.local" http://localhost:8081/todos

# 5. Validar CronJobs por entorno y ejecutar backup manual en production
kubectl get cronjob -n staging
kubectl get cronjob -n production
kubectl create job --from=cronjob/todo-db-backup-cronjob test-db-backup -n production
```

## Acceso Local a la UI de ArgoCD (`k3d`)
```bash
# Abrir port-forward (argocd-server permanece como ClusterIP para no chocar con Traefik)
kubectl port-forward svc/argocd-server -n argocd 8085:443
```
Luego abre `https://localhost:8085` (usuario: `admin`).

### Obtener la contraseña inicial de `admin`
- **PowerShell (Windows):**
  ```powershell
  [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String((kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}")))
  ```
- **Bash / Linux / macOS:**
  ```bash
  kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
  ```
