# Log Output Application (GitOps con ArgoCD + Kustomize)

Aplicación multi-contenedor (`log-writer` y `log-reader`) gestionada con **GitOps (ArgoCD + Kustomize + GitHub Actions)** para el curso **DevOps with Kubernetes 2026** (Ejercicio 4.7), desplegada automáticamente en el namespace `exercises`.

## Flujo GitOps (Ejercicio 4.7)
1. Cualquier push a `main` en `log_output/reader/**` o `log_output/writer/**` dispara `.github/workflows/log-output-gitops.yaml`.
2. GitHub Actions construye y publica en Docker Hub `dwk-log-writer:<GITHUB_SHA>` y `dwk-log-reader:<GITHUB_SHA>`.
3. Actualiza `manifests/kustomization.yaml` con `kustomize edit set image` y hace commit con `[skip ci]` para evitar bucles.
4. ArgoCD (`argocd/log-output-app.yaml`, `prune: true`, `selfHeal: true`) detecta el cambio y sincroniza automáticamente `log_output/manifests` en el namespace `exercises`.

## Aplicar la Application de ArgoCD
```bash
kubectl apply -f ../argocd/log-output-app.yaml
kubectl get application log-output -n argocd
```

## Validación Local con Kustomize
```bash
kubectl kustomize manifests/
curl http://localhost:8081/
```
