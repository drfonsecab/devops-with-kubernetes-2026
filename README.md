# DevOps with Kubernetes 2026 (MOOC.fi)

Este repositorio contiene las soluciones y proyectos del curso **[DevOps with Kubernetes 2026](https://devopswithkubernetes.com/)** impartido por la **Universidad de Helsinki (MOOC.fi)**.

- **Estudiante / Usuario de GitHub:** [@drfonsecab](https://github.com/drfonsecab)
- **Repositorio:** [devops-with-kubernetes-2026](https://github.com/drfonsecab/devops-with-kubernetes-2026)
- **Visibilidad:** Público (acceso directo para el evaluador @mattiluukkainen).

---

## 📁 Estructura del Repositorio

El repositorio sigue un esquema modular donde cada aplicación o componente se desarrolla en su propio directorio independiente:

`	ext
.
├── .gitignore
├── README.md                      # Índice maestro de ejercicios y entregas
├── log_output/                    # Aplicación 'Log Output' (generador/lector de hashes)
│   ├── manifests/                 # Manifiestos de Kubernetes (Deployment, Service, etc.)
│   ├── src/                       # Código fuente de la aplicación
│   ├── Dockerfile
│   └── README.md                  # Instrucciones para ejecutar y probar la aplicación
├── todo_app/                      # Aplicación principal del curso 'Todo App' (Project)
│   ├── manifests/
│   ├── src/
│   ├── Dockerfile
│   └── README.md
└── ping_pong/                     # Aplicación 'Ping-Pong' (contador de solicitudes)
    ├── manifests/
    ├── src/
    ├── Dockerfile
    └── README.md
`

> **Nota:** Cada carpeta de aplicación contiene su propio README.md con las instrucciones específicas para construir la imagen Docker, desplegar los manifiestos en el clúster (k3d/GKE) y verificar su funcionamiento.

---

## ⚡ Regla Crítica de Entregas y Enlaces

> ⚠️ **IMPORTANTE (Regla de evaluación del MOOC):**
> Los enlaces a los ejercicios completados en este README.md **NO** deben apuntar a la rama main, sino directamente a la carpeta de la aplicación dentro del **GitHub Release / Tag** correspondiente al ejercicio.
>
> **Formato requerido:**
> https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/<tag>/<directorio-de-la-app>
>
> *Ejemplo:* https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.1/log_output

---

## 🔁 Flujo de Trabajo por Ejercicio

Cada vez que se complete un ejercicio:

1. **Desarrollar y probar:** Realizar los cambios de código y/o manifiestos en la carpeta de la aplicación correspondiente (ej. /log_output).
2. **Commit y Push:** Confirmar los cambios y subirlos a la rama principal:
   `ash
   git add .
   git commit -m "feat(1.1): complete exercise 1.1 log output app"
   git push origin main
   `
3. **Crear GitHub Release / Tag:** Generar un Release con el tag coincidiendo exactamente con el número de ejercicio (ej. 1.1):
   - Con GitHub CLI:
     `ash
     gh release create 1.1 --title "1.1" --notes "Solución para el ejercicio 1.1"
     `
   - O vía web en GitHub en la sección **Releases -> Draft a new release** (Tag: 1.1, Title: 1.1).
4. **Actualizar el índice:** Editar este README.md raíz enlazando el ejercicio al tag recién creado:
   `markdown
   | 1.1 | Getting started | /log_output | [Ver entrega (Tag 1.1)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.1/log_output) | ✅ Completado |
   `
5. **Commit y Push final del README:**
   `ash
   git add README.md
   git commit -m "docs: link exercise 1.1 in README"
   git push origin main
   `

---

## 📚 Índice de Ejercicios por Capítulo

### Chapter 2: Kubernetes basics

| Ejercicio | Descripción / Tema | Aplicación | Enlace a Release / Tag | Estado |
| :---: | :--- | :--- | :--- | :---: |
| **1.1** | First deploy (Log Output) | /log_output | [Solución (Tag 1.1)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.1/log_output) | ✅ Completado |
| **1.2** | Project v0.1 (Todo App) | /todo_app | [Solución (Tag 1.2)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.2/todo_app) | ✅ Completado |
| **1.3** | Declarative approach | /log_output | [Solución (Tag 1.3)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.3/log_output) | ✅ Completado |
| **1.4** | Project v0.2 | /todo_app | [Solución (Tag 1.4)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.4/todo_app) | ✅ Completado |
| **1.5** | Project v0.3 | /todo_app | [Solución (Tag 1.5)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.5/todo_app) | ✅ Completado |
| **1.6** | Project v0.4 | /todo_app | [Solución (Tag 1.6)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.6/todo_app) | ✅ Completado |
| **1.7** | External access with Ingress | /log_output | [Solución (Tag 1.7)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.7/log_output) | ✅ Completado |
| **1.8** | Project v0.5 | /todo_app | [Solución (Tag 1.8)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.8/todo_app) | ✅ Completado |
| **1.9** | More services (Ping-Pong) | /ping_pong | [Solución (Tag 1.9)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.9/ping_pong) | ✅ Completado |
| **1.10** | Split log output | /log_output | [Solución (Tag 1.10)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.10/log_output) | ✅ Completado |
| **1.11** | Persisting data / Volumes | /log_output | [Solución (Tag 1.11)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.11/log_output) | ✅ Completado |
| **1.12** | Project v0.6 | /todo_app | [Solución (Tag 1.12)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.12/todo_app) | ✅ Completado |
| **1.13** | Project v0.7 | /todo_app | [Solución (Tag 1.13)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/1.13/todo_app) | ✅ Completado |

---

### Chapter 3: More building blocks

| Ejercicio | Descripción / Tema | Aplicación | Enlace a Release / Tag | Estado |
| :---: | :--- | :--- | :--- | :---: |
| **2.1** | Connecting pods | /log_output & /ping_pong | [Solución (Tag 2.1)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.1/log_output) | ✅ Completado |
| **2.2** | Project v0.8 | /todo_app | [Solución (Tag 2.2)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.2/todo_app) | ✅ Completado |
| **2.3** | Keep them separated (Namespace exercises) | /log_output & /ping_pong | [Solución (Tag 2.3)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.3/log_output) | ✅ Completado |
| **2.4** | Project v0.9 (Namespace project) | /todo_app & /todo_backend | [Solución (Tag 2.4)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.4/todo_app) | ✅ Completado |
| **2.5** | Documentation and ConfigMaps | /log_output | [Solución (Tag 2.5)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.5/log_output) | ✅ Completado |
| **2.6** | The project, step 10 (ConfigMaps) | /todo_app & /todo_backend | [Solución (Tag 2.6)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.6/todo_app) | ✅ Completado |
| **2.7** | Stateful applications (PostgreSQL) | /ping_pong | [Solución (Tag 2.7)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.7/ping_pong) | ✅ Completado |
| **2.8** | The project, step 11 (PostgreSQL) | /todo_backend & /todo_app | [Solución (Tag 2.8)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.8/todo_backend) | ✅ Completado |
| **2.9** | The project, step 12 (Wikipedia CronJob) | /todo_backend | [Solución (Tag 2.9)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.9/todo_backend) | ✅ Completado |
| **2.10** | The project, step 13 (Monitoring + Logging) | /todo_backend & /monitoring | [Solución (Tag 2.10)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/2.10/todo_backend) | ✅ Completado |

---

### Chapter 4: To the cloud

| Ejercicio | Descripción / Tema | Aplicación | Enlace a Release / Tag | Estado |
| :---: | :--- | :--- | :--- | :---: |
| **3.1** | Cloud deployment (GKE) | /log_output & /ping_pong | [Pendiente](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.1/log_output) | ⏳ Pendiente |
| **3.2** | Automated deployment for project | /todo_app | [Pendiente](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.2/todo_app) | ⏳ Pendiente |
| **3.3** | To the Gateway (Gateway API + Envoy Gateway) | /log_output & /ping_pong | [Solución (Tag 3.3)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.3/log_output) | ✅ Completado |
| **3.4** | Rewritten routing (`HTTPRoute` `URLRewrite`) | /ping_pong | [Solución (Tag 3.4)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.4/ping_pong) | ✅ Completado |
| **3.5** | DBaaS vs DIY Comparison | Documentación | [Pendiente](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.5/) | ⏳ Pendiente |
| **3.6** | Resource limits & requests | /log_output / /todo_app | [Pendiente](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.6/todo_app) | ⏳ Pendiente |
| **3.7** | Cloud PVC persistence | /todo_app | [Pendiente](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.7/todo_app) | ⏳ Pendiente |
| **3.8** | Horizontal Pod Autoscaler (HPA) | /todo_app | [Pendiente](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.8/todo_app) | ⏳ Pendiente |
| **3.9** | DBaaS vs DIY (Google Cloud SQL vs PostgreSQL on K8s) | /project | [Solución (Tag 3.9)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.9/project/README.md) | ✅ Completado |
| **3.10** | Project v1.2 | /todo_app | [Pendiente](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.10/todo_app) | ⏳ Pendiente |
| **3.11** | The project, step 19 (Resource `requests` & `limits`) | /project & /todo_app | [Solución (Tag 3.11)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/3.11/project) | ✅ Completado |

---

### Chapter 5: GitOps and friends

| Ejercicio | Descripción / Tema | Aplicación | Enlace a Release / Tag | Estado |
| :---: | :--- | :--- | :--- | :---: |
| **4.1** | Readiness probe | /log_output & /ping_pong | [Solución (Tag 4.1)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.1/log_output) | ✅ Completado |
| **4.2** | The project, step 21 (Probes & Break button) | /todo_app & /todo_backend | [Solución (Tag 4.2)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.2/todo_app) | ✅ Completado |
| **4.3** | Prometheus (`kube_pod_info` PromQL) | /monitoring | [Solución (Tag 4.3)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.3/monitoring) | ✅ Completado |
| **4.4** | Your canary (Argo Rollouts + CPU AnalysisTemplate) | /ping_pong | [Solución (Tag 4.4)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.4/ping_pong) | ✅ Completado |
| **4.5** | The project, step 22 (`Done` & `PUT /todos/<id>`) | /todo_app & /todo_backend | [Solución (Tag 4.5)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.5/todo_app) | ✅ Completado |
| **4.6** | The project, step 23 (NATS & Broadcaster Queue Groups) | /broadcaster & /todo_backend | [Solución (Tag 4.6)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.6/broadcaster) | ✅ Completado |
| **4.7** | Baby steps to GitOps (ArgoCD + Kustomize + GHA) | /log_output & /argocd | [Solución (Tag 4.7)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.7/log_output) | ✅ Completado |
| **4.8** | The project, step 24 (Full-project GitOps with ArgoCD) | /project & /argocd | [Solución (Tag 4.8)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.8/project) | ✅ Completado |
| **4.9** | The project, step 25 (`staging` & `production` Kustomize overlays) | /project & /broadcaster | [Solución (Tag 4.9)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.9/project) | ✅ Completado |
| **4.10** | The project, the grande finale (Separate code & config repos) | /project & [Config Repo](https://github.com/drfonsecab/devops-with-kubernetes-2026-config) | [Solución (Tag 4.10)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/4.10/project) | ✅ Completado |

> **Repositorio de Configuración GitOps (Ejercicio 4.10):** Todos los manifiestos Kustomize (`base/`, `overlays/staging/`, `overlays/production/`) y las definiciones de ArgoCD del proyecto se encuentran separados en **[https://github.com/drfonsecab/devops-with-kubernetes-2026-config](https://github.com/drfonsecab/devops-with-kubernetes-2026-config)**, actualizado automáticamente vía GitHub Actions + SSH Deploy Key.

---

### Chapter 6: Under the hood

| Ejercicio | Descripción / Tema | Aplicación | Enlace a Release / Tag | Estado |
| :---: | :--- | :--- | :--- | :---: |
| **5.1** | DIY CRD & Controller (`DummySite`) | /dummysite | [Solución (Tag 5.1)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/5.1/dummysite) | ✅ Completado |
| **5.2** | Getting started with Istio service mesh (Ambient + Kiali) | /service_mesh | [Solución (Tag 5.2)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/5.2/service_mesh) | ✅ Completado |
| **5.3** | Log app, the Service Mesh Edition (`greeter` 75% / 25% split) | /service_mesh & /greeter | [Solución (Tag 5.3)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/5.3/service_mesh) | ✅ Completado |
| **5.4** | Wikipedia with init and sidecar | /wikipedia_app | [Solución (Tag 5.4)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/5.4/wikipedia_app) | ✅ Completado |
| **5.5** | Custom Resource Definitions (CRDs) | Controladores / CRD | [Pendiente](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/5.5/) | ⏳ Pendiente |
| **5.6** | Trying serverless (Knative Serving + Kourier + Magic DNS) | /serverless | [Solución (Tag 5.6)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/5.6/serverless) | ✅ Completado |
| **5.7** | Deploy to serverless (`ping_pong` Knative Service + `log_output`) | /serverless & /ping_pong | [Solución (Tag 5.7)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/5.7/serverless) | ✅ Completado |
| **5.8** | Landscape (CNCF Cloud Native Landscape) | /landscape | [Solución (Tag 5.8)](https://github.com/drfonsecab/devops-with-kubernetes-2026/tree/5.8/landscape) | ✅ Completado |