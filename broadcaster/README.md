# Broadcaster Service (NATS Queue Groups -> Generic Webhook)

Microservicio asíncrono suscriptor de eventos NATS desarrollado para **DevOps with Kubernetes 2026** (Ejercicio 4.6), desplegado con **6 réplicas** en el namespace `project`.

## Arquitectura con NATS Queue Groups
- **NATS** instalado vía Helm en el namespace `nats` (`my-nats`, con `promExporter.enabled=true`).
- `todo_backend` publica eventos JSON (`created` y `updated`) en el subject `todos.events` sobre `nats://my-nats.nats.svc.cluster.local:4222`.
- Las **6 réplicas** de `broadcaster` se suscriben usando el mismo **Queue Group** (`queue="broadcaster-queue"`), lo que garantiza que NATS entregue cada evento a **una sola réplica** (balanceado automáticamente y con **0 duplicados**).
- La réplica seleccionada reenvía un `HTTP POST` en formato **Generic JSON** hacia `EXTERNAL_URL`:
  ```json
  {
    "user": "bot",
    "message": "A todo was created: <content> (id=<id>, done=<done>)"
  }
  ```

## Configuración (`ConfigMap: broadcaster-config`)
Definido en `manifests/configmap.yaml` e inyectado vía `envFrom.configMapRef`:

| Variable | Valor por defecto | Descripción |
| :--- | :--- | :--- |
| `NATS_URL` | `nats://my-nats.nats.svc.cluster.local:4222` | Endpoint interno del servidor NATS |
| `NATS_SUBJECT` | `todos.events` | Subject NATS de eventos de TODOs |
| `NATS_QUEUE_GROUP` | `broadcaster-queue` | Queue Group compartido entre las 6 réplicas |
| `EXTERNAL_URL` | `https://webhook.site/replace-with-your-webhook-id` | URL del webhook genérico externo (o receptor de pruebas interno) |
| `BOT_USER` | `bot` | Campo `"user"` del payload Generic |

## Instalación de NATS y Despliegue (k3d)
```bash
# 1. Instalar NATS con Helm
helm repo add nats https://nats-io.github.io/k8s/helm/charts/
helm repo update
helm upgrade --install my-nats nats/nats \
  --namespace nats --create-namespace \
  --set promExporter.enabled=true

# 2. Construir e importar broadcaster:4.6
docker build -t broadcaster:4.6 .
k3d image import broadcaster:4.6 -c k3s-default

# 3. Desplegar 6 réplicas en project
kubectl apply -f manifests/
kubectl get pods -n project -l app=broadcaster
kubectl logs -n project -l app=broadcaster --prefix=true
```
