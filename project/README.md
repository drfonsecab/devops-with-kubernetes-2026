# Project GitOps (ArgoCD + Kustomize + GitHub Actions)

Configuración unificada de **GitOps** para el proyecto completo (`todo_app`, `todo_backend`, `broadcaster`, PostgreSQL `StatefulSet` y `CronJob` de Wikipedia) en el namespace `project` (Ejercicio 4.8).

## Estructura Unificada
- **`manifests/kustomization.yaml`**: Consolida todos los manifiestos *namespace-scoped* del proyecto dentro de una sola raíz compatible con ArgoCD/Kustomize (sin referencias `../`) y mapea los placeholders `PROJECT/TODO_APP`, `PROJECT/TODO_BACKEND` y `PROJECT/BROADCASTER`.
- **Recursos preservados fuera de pruning:** `todo-db-secret` (credenciales), `StorageClass` (`todo-pv-sc`) y `PersistentVolume` (`todo-pv`, *cluster-scoped*) permanecen gestionados de forma independiente en el clúster para que `prune: true` de ArgoCD nunca elimine secretos ni datos persistentes.
- **`.github/workflows/project-gitops.yaml`**: Ante cada push a `main` en `todo_app/**`, `todo_backend/**` o `broadcaster/**` (excluyendo `README.md`):
  1. Construye y publica en Docker Hub `dwk-todo-app:<GITHUB_SHA>`, `dwk-todo-backend:<GITHUB_SHA>` y `dwk-broadcaster:<GITHUB_SHA>`.
  2. Actualiza `project/manifests/kustomization.yaml` con `kustomize edit set image`.
  3. Hace commit y push automático con `[skip ci]`.
- **`../argocd/project-app.yaml`**: `Application` de ArgoCD apuntando a `project/manifests` en la rama `main` con `prune: true` y `selfHeal: true`.

## Despliegue y Validación
```bash
# Validar manifiestos Kustomize localmente
kubectl kustomize manifests/

# Registrar la aplicación en ArgoCD
kubectl apply -f ../argocd/project-app.yaml
kubectl get applications -n argocd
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
