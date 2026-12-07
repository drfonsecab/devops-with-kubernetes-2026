# CNCF Cloud Native Landscape (Exercise 5.8)

Mapeo de los proyectos y tecnologías de la [CNCF Cloud Native Landscape](https://landscape.cncf.io/) utilizados durante el curso **DevOps with Kubernetes 2026** (y fuera del curso), diferenciando entre uso **directo** (círculo verde `#00B843`) y dependencias usadas **indirectamente** (círculo rojo `#E61919`).

![CNCF Cloud Native Landscape](./cncf-landscape-circled.png)

> **Leyenda:** **Verde (`#00B843`)** = Proyectos usados directamente (14) · **Rojo (`#E61919`)** = Dependencias usadas indirectamente (6). Ningún proyecto marcado en verde se repite en rojo.

---

## Proyectos usados directamente (Círculo Verde — 14)

1. **Kubernetes** *(Orchestration & Management → Scheduling & Orchestration)*: Orquestador central utilizado en todos los capítulos del curso (`Deployments`, `StatefulSets`, `Services`, `Ingresses`, `ConfigMaps`, `Secrets`, `CronJobs`, `RBAC`, `CRDs` y `Gateway API`).
2. **Helm** *(App Definition and Development → Application Definition & Image Build)*: Gestor de paquetes utilizado para instalar el stack de monitoreo (Prometheus, Grafana, Loki, Alloy/k8s-monitoring) en el Capítulo 3 (Ej. 2.10) y NATS en el Capítulo 5 (Ej. 4.6).
3. **Prometheus** *(Observability and Analysis → Observability)*: Recolección de métricas, consultas PromQL (`kube_pod_info`, `container_cpu_usage_seconds_total`), análisis canary con Argo Rollouts (`AnalysisTemplate`, Ej. 4.4) y fuente de métricas L4/L7 para Kiali (Ej. 5.2–5.3).
4. **Grafana** *(Observability and Analysis → Observability)*: Visualización de métricas y logs en el Capítulo 3 (Ej. 2.10), y utilizado también *outside of the course*.
5. **Grafana Loki** *(Observability and Analysis → Observability)*: Agregación y consulta centralizada de logs de pods (como los mensajes rechazados de `todo_backend` en el Ej. 2.10).
6. **Argo** *(App Definition and Development → Continuous Integration & Delivery)*: **Argo Rollouts** para despliegues progresivos canary con rollback automático (Ej. 4.4) y **Argo CD** para entrega continua declarativa GitOps multi-entorno y multi-repositorio (Ej. 4.7–4.10).
7. **NATS** *(App Definition and Development → Streaming & Messaging)*: Broker de mensajería pub/sub con **Queue Groups** conectando `todo_backend` con múltiples réplicas de `broadcaster` sin duplicados (Ej. 4.6, 4.9–4.10).
8. **Istio** *(Orchestration & Management → Service Mesh)*: Service Mesh en **Ambient Mode** (sin sidecars, con `ztunnel`, `istio-cni-node` y waypoint proxies) y traffic splitting L7 75%/25% con Gateway API `HTTPRoute` (Ej. 5.2–5.3).
9. **Kiali** *(Observability and Analysis → Observability)*: Consola y grafo de observabilidad del Service Mesh conectada a Prometheus para inspeccionar el tráfico de `bookinfo` y `log-mesh` (Ej. 5.2–5.3).
10. **Knative** *(Orchestration & Management → Scheduling & Orchestration)*: Plataforma serverless (**Knative Serving** + Kourier + Magic DNS `sslip.io`) con *scale-to-zero*, *cold start* y *traffic splitting* para `hello` y `ping_pong` (Ej. 5.6–5.7).
11. **NGINX** *(Orchestration & Management → Service Proxy)*: Servidor web ligero (`nginx:alpine`) sirviendo copias HTML generadas por `initContainer` y sidecar en `dummysite` (Ej. 5.1) y `wikipedia_app` (Ej. 5.4), además de uso previo *outside of the course*.
12. **PostgreSQL** *(App Definition and Development → Database)*: Base de datos relacional desplegada como `StatefulSet` con almacenamiento persistente y backups automáticos (`pg_dump`) para `ping_pong` y `todo_backend` (Cap. 3, 5 y 6), y ampliamente usada *outside of the course*.
13. **Docker** *(CNCF Members → Silver)*: Construcción, empaquetado y distribución de imágenes de contenedores en todos los capítulos del curso (Dockerfiles, Docker Hub, `k3d`) y uso habitual *outside of the course*.
14. **GitHub Actions** *(App Definition and Development → Continuous Integration & Delivery)*: Pipelines CI/CD GitOps para build/push automático a Docker Hub y actualización de overlays Kustomize en repositorios de código y configuración (Ej. 4.7–4.10), así como *outside of the course*.

---

## Dependencias usadas indirectamente (Círculo Rojo — 6)

1. **K3s** *(Platform → Certified Kubernetes - Distribution)*: Distribución ligera de Kubernetes ejecutada internamente dentro de los clústeres locales `k3d` (`k3s-default` y `knative`) durante todo el curso.
2. **containerd** *(Runtime → Container Runtime)*: Container runtime subyacente utilizado tanto por los nodos de `k3s`/`k3d` como por el motor de Docker para ejecutar todos los contenedores del curso.
3. **Flannel** *(Runtime → Cloud Native Network)*: Plugin CNI de red por defecto en `k3s` encargado de la conectividad pod-a-pod entre nodos del clúster.
4. **CoreDNS** *(Orchestration & Management → Coordination & Service Discovery)*: Servidor DNS interno del clúster Kubernetes encargado de resolver nombres de `Service` y FQDNs entre namespaces (ej. `pingpong.exercises.svc.cluster.local`).
5. **Traefik** *(Orchestration & Management → API Gateway)*: Ingress controller integrado por defecto en `k3s`/`k3d` encargado de enrutar el tráfico HTTP de entrada en `localhost:8081` en los Capítulos 2–6 (Ej. 1.x–5.4).
6. **Envoy** *(Orchestration & Management → Service Proxy)*: Proxy L7 de red subyacente en los Gateways y Waypoint proxies de Istio Ambient Mode (Ej. 5.2–5.3) y en el gateway **Kourier** de Knative Serving (Ej. 5.6–5.7).
