# Project GitOps — Separate Code & Config Repositories (ArgoCD + Kustomize + GitHub Actions)

Configuración **GitOps** multi-entorno (`staging` y `production`) con **separación estricta de repositorios de código y configuración** (Ejercicio **4.10 — *The project, the grande finale***).

## Repositorios Separados (Arquitectura GitOps)
- **Repositorio de Código y CI (este repo):** [https://github.com/drfonsecab/devops-with-kubernetes-2026](https://github.com/drfonsecab/devops-with-kubernetes-2026)
  - Aloja el código fuente de `todo_app`, `todo_backend` y `broadcaster`, así como los workflows de GitHub Actions (`.github/workflows/project-staging.yaml` y `.github/workflows/project-production.yaml`).
  - Ya **no** almacena `project/base` ni `project/overlays`; esos manifiestos viven exclusivamente en el repositorio de configuración.
- **Repositorio de Configuración (Single Source of Truth para ArgoCD):** [https://github.com/drfonsecab/devops-with-kubernetes-2026-config](https://github.com/drfonsecab/devops-with-kubernetes-2026-config)
  - Contiene `base/`, `overlays/staging/`, `overlays/production/`, `argocd/` y su propio `README.md`.
  - Observado directamente por ArgoCD (`project-staging` y `project-production`).

## Flujo Cross-Repo CI/CD (GitHub Actions -> Deploy Key -> Config Repo -> ArgoCD)
1. **Staging (`.github/workflows/project-staging.yaml`):**
   - Ante cada push a `main` en `todo_app/**`, `todo_backend/**` o `broadcaster/**` (excluyendo `README.md`), construye y sube a Docker Hub las 3 imágenes etiquetadas con `:${GITHUB_SHA}`.
   - Hace checkout de `drfonsecab/devops-with-kubernetes-2026-config` (`main`) mediante una **SSH Deploy Key** con permisos de escritura almacenada en el secret `CONFIG_REPO_DEPLOY_KEY`.
   - Ejecuta `kustomize edit set image` en `overlays/staging/` y realiza commit y push automático al repositorio de configuración.
   - ArgoCD (`project-staging`) sincroniza el namespace `staging` (`host: staging.local`, `broadcaster` con `BROADCAST_ENABLED="false"` en modo *log-only*, sin `CronJob` de backup).
2. **Production (`.github/workflows/project-production.yaml`):**
   - Ante cada push de tag `v*` (ej. `v1.1.0`), construye y sube las 3 imágenes etiquetadas con `:${GITHUB_REF_NAME}`.
   - Actualiza `overlays/production/kustomization.yaml` en `drfonsecab/devops-with-kubernetes-2026-config` y hace push a `main`.
   - ArgoCD (`project-production`) sincroniza el namespace `production` (`host: production.local`, `broadcaster` con `BROADCAST_ENABLED="true"` y 6 réplicas, más `todo-db-backup-cronjob` diario con `pg_dump`).
3. **Secretos fuera de Git/ArgoCD:**
   - `todo-db-secret` se gestiona manualmente en los namespaces `staging` y `production`, fuera de ambos repositorios y protegido de `prune: true`.

## Registro en ArgoCD y Validación (`k3d`)
```bash
# Aplicar las Application de ArgoCD apuntando al repo de configuración
kubectl apply -f ../argocd/project-staging-app.yaml
kubectl apply -f ../argocd/project-production-app.yaml
kubectl get applications -n argocd -o custom-columns=NAME:.metadata.name,SYNC:.status.sync.status,HEALTH:.status.health.status,REPO:.spec.source.repoURL,PATH:.spec.source.path

# Probar ambos entornos vía Host header (Traefik en puerto 8081)
curl -H "Host: staging.local" http://localhost:8081/todos
curl -H "Host: production.local" http://localhost:8081/todos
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
