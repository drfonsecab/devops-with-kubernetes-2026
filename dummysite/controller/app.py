import logging
import sys
import time
from kubernetes import client, config, watch
from kubernetes.client.exceptions import ApiException

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("dummysite-controller")

GROUP = "stable.dwk"
VERSION = "v1"
PLURAL = "dummysites"


def load_kube_configuration():
    try:
        config.load_incluster_config()
        logger.info("Loaded in-cluster Kubernetes configuration.")
    except config.ConfigException:
        config.load_kube_config()
        logger.info("Loaded local kubeconfig configuration.")


def build_owner_reference(name, uid):
    return client.V1OwnerReference(
        api_version=f"{GROUP}/{VERSION}",
        kind="DummySite",
        name=name,
        uid=uid,
        controller=True,
        block_owner_deletion=True,
    )


def build_deployment(name, namespace, website_url, owner_ref):
    app_label = f"dummysite-{name}"
    dep_name = app_label

    fetch_script = (
        'set -eu; '
        'echo "Fetching $WEBSITE_URL ..."; '
        'curl -fsSL -A "DevOpsWithKubernetesDummySite/1.0 (https://github.com/drfonsecab/devops-with-kubernetes-2026)" '
        '"$WEBSITE_URL" -o /html/index.html; '
        'echo "Saved /html/index.html ($(wc -c < /html/index.html) bytes)"'
    )

    init_container = client.V1Container(
        name="fetch-website",
        image="curlimages/curl:latest",
        env=[client.V1EnvVar(name="WEBSITE_URL", value=website_url)],
        command=["/bin/sh", "-c", fetch_script],
        volume_mounts=[client.V1VolumeMount(name="html-volume", mount_path="/html")],
    )

    nginx_container = client.V1Container(
        name="nginx",
        image="nginx:alpine",
        ports=[client.V1ContainerPort(container_port=80)],
        volume_mounts=[
            client.V1VolumeMount(
                name="html-volume",
                mount_path="/usr/share/nginx/html",
                read_only=True,
            )
        ],
    )

    pod_spec = client.V1PodSpec(
        init_containers=[init_container],
        containers=[nginx_container],
        volumes=[
            client.V1Volume(
                name="html-volume",
                empty_dir=client.V1EmptyDirVolumeSource(),
            )
        ],
    )

    return client.V1Deployment(
        api_version="apps/v1",
        kind="Deployment",
        metadata=client.V1ObjectMeta(
            name=dep_name,
            namespace=namespace,
            labels={"app": app_label, "managed-by": "dummysite-controller"},
            owner_references=[owner_ref],
        ),
        spec=client.V1DeploymentSpec(
            replicas=1,
            selector=client.V1LabelSelector(match_labels={"app": app_label}),
            template=client.V1PodTemplateSpec(
                metadata=client.V1ObjectMeta(
                    labels={"app": app_label, "managed-by": "dummysite-controller"}
                ),
                spec=pod_spec,
            ),
        ),
    )


def build_service(name, namespace, owner_ref):
    app_label = f"dummysite-{name}"
    svc_name = f"dummysite-{name}-svc"

    return client.V1Service(
        api_version="v1",
        kind="Service",
        metadata=client.V1ObjectMeta(
            name=svc_name,
            namespace=namespace,
            labels={"app": app_label, "managed-by": "dummysite-controller"},
            owner_references=[owner_ref],
        ),
        spec=client.V1ServiceSpec(
            type="ClusterIP",
            selector={"app": app_label},
            ports=[client.V1ServicePort(port=80, target_port=80)],
        ),
    )


def build_ingress(name, namespace, owner_ref):
    app_label = f"dummysite-{name}"
    ing_name = f"dummysite-{name}-ingress"
    svc_name = f"dummysite-{name}-svc"
    host = f"{name}.dummysite.local"

    return client.V1Ingress(
        api_version="networking.k8s.io/v1",
        kind="Ingress",
        metadata=client.V1ObjectMeta(
            name=ing_name,
            namespace=namespace,
            labels={"app": app_label, "managed-by": "dummysite-controller"},
            owner_references=[owner_ref],
        ),
        spec=client.V1IngressSpec(
            rules=[
                client.V1IngressRule(
                    host=host,
                    http=client.V1HTTPIngressRuleValue(
                        paths=[
                            client.V1HTTPIngressPath(
                                path="/",
                                path_type="Prefix",
                                backend=client.V1IngressBackend(
                                    service=client.V1IngressServiceBackend(
                                        name=svc_name,
                                        port=client.V1ServiceBackendPort(number=80),
                                    )
                                ),
                            )
                        ]
                    ),
                )
            ]
        ),
    )


def reconcile_dummysite(apps_api, core_api, net_api, obj, event_type):
    metadata = obj.get("metadata", {})
    spec = obj.get("spec", {})

    name = metadata.get("name")
    namespace = metadata.get("namespace", "default")
    uid = metadata.get("uid")
    website_url = spec.get("website_url", "").strip()

    if not name or not uid or not website_url:
        logger.warning(
            "Skipping invalid DummySite event=%s metadata=%s spec=%s",
            event_type,
            metadata,
            spec,
        )
        return

    logger.info(
        "Reconciling DummySite %s/%s (event=%s, website_url=%s)",
        namespace,
        name,
        event_type,
        website_url,
    )

    owner_ref = build_owner_reference(name, uid)

    # 1. Deployment
    dep = build_deployment(name, namespace, website_url, owner_ref)
    try:
        apps_api.create_namespaced_deployment(namespace=namespace, body=dep)
        logger.info("Created Deployment %s/%s", namespace, dep.metadata.name)
    except ApiException as e:
        if e.status == 409:
            if event_type == "MODIFIED":
                apps_api.patch_namespaced_deployment(
                    name=dep.metadata.name, namespace=namespace, body=dep
                )
                logger.info("Patched existing Deployment %s/%s", namespace, dep.metadata.name)
            else:
                logger.info("Deployment %s/%s already exists (skipping)", namespace, dep.metadata.name)
        else:
            raise

    # 2. Service
    svc = build_service(name, namespace, owner_ref)
    try:
        core_api.create_namespaced_service(namespace=namespace, body=svc)
        logger.info("Created Service %s/%s", namespace, svc.metadata.name)
    except ApiException as e:
        if e.status == 409:
            logger.info("Service %s/%s already exists (skipping)", namespace, svc.metadata.name)
        else:
            raise

    # 3. Ingress
    ing = build_ingress(name, namespace, owner_ref)
    try:
        net_api.create_namespaced_ingress(namespace=namespace, body=ing)
        logger.info(
            "Created Ingress %s/%s (host=%s.dummysite.local)",
            namespace,
            ing.metadata.name,
            name,
        )
    except ApiException as e:
        if e.status == 409:
            logger.info("Ingress %s/%s already exists (skipping)", namespace, ing.metadata.name)
        else:
            raise


def main():
    load_kube_configuration()
    custom_api = client.CustomObjectsApi()
    apps_api = client.AppsV1Api()
    core_api = client.CoreV1Api()
    net_api = client.NetworkingV1Api()

    logger.info("Starting DummySite controller watch loop for %s/%s (%s)...", GROUP, VERSION, PLURAL)

    while True:
        w = watch.Watch()
        try:
            for event in w.stream(
                custom_api.list_cluster_custom_object,
                group=GROUP,
                version=VERSION,
                plural=PLURAL,
                timeout_seconds=300,
            ):
                event_type = event.get("type")
                obj = event.get("object", {})
                metadata = obj.get("metadata", {})
                name = metadata.get("name", "?")
                namespace = metadata.get("namespace", "default")

                if event_type in ("ADDED", "MODIFIED"):
                    try:
                        reconcile_dummysite(apps_api, core_api, net_api, obj, event_type)
                    except Exception as e:
                        logger.error(
                            "Failed to reconcile DummySite %s/%s: %s",
                            namespace,
                            name,
                            e,
                        )
                elif event_type == "DELETED":
                    logger.info(
                        "DummySite %s/%s deleted; Kubernetes GC will clean up owned resources via ownerReferences.",
                        namespace,
                        name,
                    )
        except ApiException as e:
            if e.status == 410:
                logger.info("Watch resourceVersion expired (410 Gone); reconnecting watch stream...")
            else:
                logger.warning("Kubernetes API error in watch loop (status=%s): %s", e.status, e)
                time.sleep(3)
        except Exception as e:
            logger.warning("Watch stream interrupted: %s; reconnecting in 3s...", e)
            time.sleep(3)
        finally:
            w.stop()


if __name__ == "__main__":
    main()
