# Wikipedia App with Init and Sidecar Containers (Exercise 5.4)

Aplicación desplegada en Kubernetes que sirve páginas de Wikipedia mediante **tres contenedores en un mismo Pod** compartiendo un volumen `emptyDir` (`www-content`) para **DevOps with Kubernetes 2026** (Chapter 6, Ejercicio **5.4**).

## Arquitectura del Pod (`wikipedia-app-dep`)
1. **`initContainer` (`wiki-init`, `curlimages/curl:latest`):**
   - Se ejecuta antes del arranque de `nginx` y descarga `https://en.wikipedia.org/wiki/Kubernetes` (con `-fsSL` y `User-Agent` válido) en `/usr/share/nginx/html/index.html`.
2. **Contenedor principal (`nginx`, `nginx:alpine`):**
   - Monta el volumen `emptyDir` (`www-content`) en `/usr/share/nginx/html` (`readOnly: true`) y sirve el HTML en el puerto `80`.
3. **Contenedor sidecar (`wiki-sidecar`, `curlimages/curl:latest`):**
   - Corre en paralelo con `nginx` montando `www-content` en `/usr/share/nginx/html`.
   - En cada iteración espera un tiempo aleatorio entre **`MIN_SLEEP_SECONDS` (`300s`, 5 min)** y **`MAX_SLEEP_SECONDS` (`900s`, 15 min)**, descarga `https://en.wikipedia.org/wiki/Special:Random` en `index.html.tmp` y reemplaza `/usr/share/nginx/html/index.html` de forma **atómica** (`mv -f`), evitando que Nginx sirva contenido truncado.

## Manifiestos (`manifests/`)
- `deployment.yaml`: `Deployment` `wikipedia-app-dep` (`wiki-init` + `nginx` + `wiki-sidecar` + `emptyDir`).
- `service.yaml`: `Service` `ClusterIP` `wikipedia-app-svc` (`80 -> 80`).
- `ingress.yaml`: `Ingress` `wikipedia-app-ingress` con `host: wiki.local` (`path: /`) hacia `wikipedia-app-svc:80` para convivir sin colisiones en Traefik (`localhost:8081`).

## Despliegue y Verificación (`k3d`)
```bash
# Aplicar manifiestos
kubectl apply -f manifests/
kubectl rollout status deployment/wikipedia-app-dep -n default
kubectl get po,svc,ing -n default -l app=wikipedia-app

# Verificar la página inicial descargada por el initContainer
curl -s -H "Host: wiki.local" http://localhost:8081/ | grep -o "<title>.*</title>"

# Inspeccionar logs de wiki-init y wiki-sidecar
kubectl logs deployment/wikipedia-app-dep -n default -c wiki-init
kubectl logs deployment/wikipedia-app-dep -n default -c wiki-sidecar
```
