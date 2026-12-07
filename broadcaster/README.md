# Broadcaster Service (NATS Queue Groups -> Generic Webhook / Log-Only Mode)

Microservicio asíncrono suscriptor de eventos NATS desarrollado para **DevOps with Kubernetes 2026** (Ejercicios 4.6 y 4.9), desplegado mediante Kustomize en `staging` (2 réplicas en modo *log-only*) y `production` (6 réplicas con envío HTTP externo).

## Arquitectura con NATS Queue Groups
- **NATS** instalado vía Helm en el namespace `nats` (`my-nats`, con `promExporter.enabled=true`).
- `todo_backend` publica eventos JSON (`created` y `updated`) sobre `nats://my-nats.nats.svc.cluster.local:4222` en subjects aislados por entorno (`todos.events.staging` / `todos.events.production`).
- Las réplicas de `broadcaster` comparten un **Queue Group** por entorno (`broadcaster-staging-queue` / `broadcaster-production-queue`), garantizando entrega a **una sola réplica** (0 duplicados).
- Comportamiento controlado por `BROADCAST_ENABLED`:
  - **`BROADCAST_ENABLED="true"` (`production`):** reenvía un `HTTP POST` en formato **Generic JSON** hacia `EXTERNAL_URL`:
    ```json
    {
      "user": "bot",
      "message": "A todo was created: <content> (id=<id>, done=<done>)"
    }
    ```
  - **`BROADCAST_ENABLED="false"` (`staging`):** modo **log-only** — registra el payload completo en `stdout` (`[STAGING - LOG ONLY] Would broadcast payload: ... (EXTERNAL_URL skipped)`) sin realizar ninguna petición HTTP externa.

## Configuración (`ConfigMap: broadcaster-config`)
Definido en `project/base/broadcaster-configmap.yaml` y parcheado por entorno en `overlays/staging` y `overlays/production`:

| Variable | Valor base | Descripción |
| :--- | :--- | :--- |
| `NATS_URL` | `nats://my-nats.nats.svc.cluster.local:4222` | Endpoint interno del servidor NATS |
| `NATS_SUBJECT` | `todos.events` | Subject NATS (parcheado a `todos.events.staging` / `todos.events.production`) |
| `NATS_QUEUE_GROUP` | `broadcaster-queue` | Queue Group compartido entre réplicas del entorno |
| `EXTERNAL_URL` | `https://webhook.site/replace-with-your-webhook-id` | URL del webhook genérico externo |
| `BOT_USER` | `bot` | Campo `"user"` del payload Generic |
| `BROADCAST_ENABLED` | `"true"` | `"false"` en `staging` (solo logs); `"true"` en `production` (envío HTTP) |

## Verificación en `staging` y `production`
```bash
# Ver logs en modo log-only en staging
kubectl logs -n staging -l app=broadcaster --prefix=true

# Ver réplicas activas en production
kubectl get pods -n production -l app=broadcaster
```
