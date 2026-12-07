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

---

## DBaaS (Google Cloud SQL) vs DIY (PostgreSQL on Kubernetes)

Análisis comparativo entre delegar la base de datos a un servicio administrado (**DBaaS**, p. ej. *Google Cloud SQL for PostgreSQL*) frente a operarla por cuenta propia dentro del clúster Kubernetes (**DIY**, `StatefulSet` + `Headless Service` + `PersistentVolumeClaim`, como se implementó en `todo_backend`), correspondiente al **Ejercicio 3.9**.

| Criterio | DBaaS (Google Cloud SQL) | DIY (PostgreSQL en Kubernetes) |
| :--- | :--- | :--- |
| **Trabajo inicial** | Bajo: creación declarativa o en consola/CLI (`gcloud sql instances create`), configuración de red privada/Cloud SQL Auth Proxy e inyección de credenciales. | Medio-Alto: definir `StatefulSet`, `Headless Service`, `StorageClass`/`PVC` (`volumeClaimTemplates`), `Secret`s, `readiness`/`liveness` probes, `NetworkPolicies` y permisos de disco (`PGDATA`). |
| **Costo inicial y operativo** | Cuota fija mensual adicional por instancia (vCPU, RAM, disco SSD, IP pública/HA) con prima por servicio gestionado; menor gasto en horas de ingeniería. | Sin costo de licencia ni cuota extra de servicio si se reutiliza CPU/RAM ociosa de los nodos del clúster; mayor costo oculto en tiempo operativo y guardia (SRE/DevOps). |
| **Mantenimiento** | Automatizado: parches de seguridad, upgrades menores, replicación síncrona multi-zona, failover automático, métricas integradas y escalado vertical con mínimo downtime. | Manual o vía operadores (ej. CloudNativePG): el equipo es responsable de parches, migraciones mayores, tuning de `postgresql.conf`, alta disponibilidad/failover y monitoreo. |
| **Backups y recuperación** | Automáticos y nativos: snapshots diarios incrementales, retención configurable y **Point-in-Time Recovery (PITR)** mediante WAL en un clic. | Implementación propia: `CronJob` con `pg_dump` (como `todo-db-backup-cronjob` en `production`), gestión de secretos, destino externo (GCS/S3) y pruebas periódicas de `pg_restore`. |

### 1. Required work to initialize
- **DBaaS (Google Cloud SQL):** Requiere pocos pasos: aprovisionar la instancia administrada (eligiendo versión de PostgreSQL, región y tamaño), crear la base de datos/usuario y conectar los pods de Kubernetes mediante Private Service Connect / VPC peering o el sidecar *Cloud SQL Auth Proxy* con IAM/Workload Identity. No exige diseñar almacenamiento persistente ni topología de replicación dentro del clúster.
- **DIY en Kubernetes:** Exige construir y validar toda la infraestructura *stateful* en YAML: un `StatefulSet` con identidad de red estable, un `Headless Service`, `volumeClaimTemplates` con un `StorageClass` adecuado (en cloud, discos persistentes regionales/zonales con `Retain`), `Secret`s fuera de Git, configuración de `PGDATA` y pruebas de persistencia ante reinicios o reprogramación de pods.

### 2. Costs to initialize and operate
- **DBaaS:** Tiene un **costo directo más alto en factura cloud** incluso con tráfico bajo (una instancia pequeña *always-on* suma un costo base mensual, que se duplica al habilitar High Availability multi-zona y backups extensos). Sin embargo, reduce drásticamente el **TCO (Total Cost of Ownership)** en equipos pequeños porque ahorra decenas de horas de ingeniería al año.
- **DIY:** Tiene un **costo marginal de infraestructura muy bajo** en entornos pequeños, académicos o de *staging*, ya que aprovecha los recursos (CPU, RAM y almacenamiento) ya aprovisionados en los nodos del clúster. A escala productiva, el costo real se traslada a ingeniería/operaciones: configurar HA real, monitorear discos llenos, responder a incidentes y validar restauraciones.

### 3. Maintenance
- **DBaaS:** El proveedor aplica automáticamente parches de sistema operativo y de seguridad del motor PostgreSQL en ventanas de mantenimiento configurables, ofrece métricas y *Query Insights* listos para usar, maneja la replicación multi-zona con *failover* automático y permite escalar almacenamiento automáticamente sin intervención manual.
- **DIY:** Toda la operación recae en el equipo: planificar ventanas de actualización de PostgreSQL (especialmente saltos de versión mayor con `pg_upgrade`), gestionar certificados TLS, prevenir corrupción de datos en fallos de nodo, monitorear consumo de IOPS/disco/conexiones y operar *failover* (ya sea manualmente o asumiendo la complejidad de mantener un operador como CloudNativePG o Zalando Postgres Operator).

### 4. Backup methods and ease of usage
- **DBaaS:** Incluye respaldos automáticos diarios gestionados, snapshots bajo demanda y **Point-in-Time Recovery (PITR)** basado en archivado continuo de logs WAL, permitiendo restaurar la base de datos a un segundo exacto desde la consola o CLI con alta fiabilidad.
- **DIY:** Exige diseñar y mantener la estrategia de respaldo: por ejemplo, un `CronJob` diario ejecutando `pg_dump` (tal como `overlays/production/db-backup-cronjob.yaml` en este proyecto) y subiendo el dump cifrado a un bucket externo (GCS/S3) con políticas de retención, rotación y alertas si el job falla; además, lograr PITR real en DIY requiere herramientas adicionales como `pgBackRest` o `WAL-G`.

### 5. Pros / Cons summary & recommendation
- **DBaaS — Pros:** mínimo esfuerzo inicial, alta disponibilidad y PITR listos para producción, menor riesgo de pérdida de datos y menos carga operativa. **Contras:** mayor costo fijo mensual, *vendor lock-in* parcial y menor control sobre extensiones o parámetros avanzados del kernel/motor.
- **DIY — Pros:** costo de infraestructura casi nulo en clústeres pequeños, portabilidad total entre nubes y entornos locales (`k3d`), control completo sobre configuración y versiones. **Contras:** alta responsabilidad operativa, riesgo elevado ante errores humanos en backups/upgrades y mayor complejidad para lograr HA y PITR reales.
- **Recomendación:** Usar **DIY en Kubernetes** para desarrollo local (`k3d`), pruebas, entornos efímeros/staging y proyectos de aprendizaje donde minimizar costos y maximizar portabilidad es prioritario. Para **producción con datos críticos de negocio**, elegir **DBaaS (Google Cloud SQL / RDS / Cloud SQL)** salvo que existan requisitos estrictos de portabilidad multi-cloud, cumplimiento regulatorio o un equipo SRE dedicado que opere un Kubernetes Operator maduro (como CloudNativePG).

---

## Resource `requests` y `limits` (Ejercicio 3.11)

Todos los workloads del proyecto definen `resources.requests` y `resources.limits` sensatos de CPU y memoria tanto en los manifiestos del repositorio principal (`todo_app/manifests/`, `todo_backend/manifests/`, `broadcaster/manifests/`) como en `base/` del repositorio de configuración GitOps (`drfonsecab/devops-with-kubernetes-2026-config`):

| Workload | Contenedor | `requests.cpu` | `requests.memory` | `limits.cpu` | `limits.memory` |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `todo-app-dep` | `todo-app` | `50m` | `64Mi` | `200m` | `256Mi` |
| `todo-backend-dep` | `todo-backend` | `50m` | `64Mi` | `250m` | `256Mi` |
| `broadcaster-dep` | `broadcaster` | `25m` | `48Mi` | `150m` | `192Mi` |
| `todo-postgres-stset` | `postgres` | `100m` | `128Mi` | `500m` | `512Mi` |
| `wiki-todo-cronjob` | `wiki-todo-generator` | `25m` | `32Mi` | `100m` | `128Mi` |

### Verificación en vivo (`kubectl top pods -n staging` en `k3d`)
```text
NAME                                CPU(cores)   MEMORY(bytes)
broadcaster-dep-9767998fb-q9fr9     1m           24Mi
broadcaster-dep-9767998fb-spm4k     1m           23Mi
todo-app-dep-6b695d9c56-8h9zr       1m           16Mi
todo-backend-dep-67db657f64-kkx9c   5m           18Mi
todo-postgres-stset-0               5m           30Mi
```
Todos los pods operan en `1/1 Running` (`0` reinicios), sin `OOMKilled` ni throttling excesivo y con amplio margen frente a sus límites configurados.
