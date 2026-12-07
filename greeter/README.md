# Greeter Service (Exercise 5.3 — Istio Ambient Traffic Splitting)

Microservicio HTTP ligero desarrollado para **DevOps with Kubernetes 2026** (Chapter 6, Ejercicio **5.3**), desplegado en dos versiones (`v1` y `v2`) dentro del namespace `log-mesh` bajo **Istio Ambient Mode** con reparto de tráfico **75% / 25%**.

## Endpoints
- **`GET /`**: Responde `200 OK` (`text/plain`) con el mensaje configurado:
  - `v1`: `Hello from version 1`
  - `v2`: `Hello from version 2`
- **`GET /healthz`**: Health check (`200 OK` -> `ok`).

## Variables de Entorno
| Variable | Valor por defecto | Descripción |
| :--- | :--- | :--- |
| `PORT` | `8080` | Puerto HTTP de escucha |
| `GREETER_VERSION` | `1` | Identificador de versión (`1` o `2`) |
| `GREETING_MESSAGE` | `Hello from version <GREETER_VERSION>` | Mensaje exacto devuelto en `GET /` |

## Construcción e Importación en `k3d`
```bash
docker build -t greeter:5.3 .
k3d image import greeter:5.3 -c k3s-default
```

Los manifiestos de despliegue (`greeter-v1.yaml`, `greeter-v2.yaml`, `greeter-svc.yaml` y `greeter-httproute.yaml` con pesos `75` / `25`) se encuentran en [`../service_mesh/log_app/`](../service_mesh/log_app/).
