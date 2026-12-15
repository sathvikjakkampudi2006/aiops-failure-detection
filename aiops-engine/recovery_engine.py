import time

from kubernetes import client, config
from kubernetes.client.exceptions import ApiException

from config import (
    KUBERNETES_NAMESPACE,
    APPLICATION_LABEL,
    RECOVERY_COOLDOWN_SECONDS
)


class RecoveryEngine:

    def __init__(self):

        config.load_incluster_config()

        self.core_api = client.CoreV1Api()
        self.apps_api = client.AppsV1Api()

        self.namespace = KUBERNETES_NAMESPACE
        self.last_recovery = None

    @staticmethod
    def is_ready(pod):

        if pod.metadata.deletion_timestamp is not None:
            return False

        if pod.status.phase != "Running":
            return False

        return any(
            condition.type == "Ready"
            and condition.status == "True"
            for condition in (pod.status.conditions or [])
        )

    def get_application_pods(self):

        return self.core_api.list_namespaced_pod(
            namespace=self.namespace,
            label_selector=APPLICATION_LABEL
        ).items

    def deployment_is_stable(self):

        deployment = self.apps_api.read_namespaced_deployment(
            name="aiops-application",
            namespace=self.namespace
        )

        desired = deployment.spec.replicas or 1
        status = deployment.status

        return (
            status.observed_generation
            == deployment.metadata.generation
            and status.updated_replicas == desired
            and status.ready_replicas == desired
            and status.available_replicas == desired
            and status.replicas == desired
        )

    def recover(self, pod_name, anomaly_type):

        if anomaly_type not in (
            "HIGH_ERROR_RATE",
            "HIGH_LATENCY"
        ):
            return "SKIPPED", "Non-actionable anomaly"

        if self.last_recovery is not None:

            elapsed = time.monotonic() - self.last_recovery

            if elapsed < RECOVERY_COOLDOWN_SECONDS:
                return "SKIPPED", "Recovery cooldown active"

        try:

            if not self.deployment_is_stable():
                return "SKIPPED", "Deployment is not stable"

            pods = self.get_application_pods()

            target = next(
                (
                    pod for pod in pods
                    if pod.metadata.name == pod_name
                ),
                None
            )

            if target is None:
                return "SKIPPED", "Target pod no longer exists"

            if not self.is_ready(target):
                return "SKIPPED", "Target pod is not ready"

            healthy_alternatives = [
                pod for pod in pods
                if pod.metadata.name != pod_name
                and self.is_ready(pod)
            ]

            if not healthy_alternatives:
                return "SKIPPED", "No other ready replica"

            previous_uids = {
                pod.metadata.uid for pod in pods
            }

            eviction = client.V1Eviction(
                metadata=client.V1ObjectMeta(
                    name=pod_name,
                    namespace=self.namespace
                ),
                delete_options=client.V1DeleteOptions(
                    preconditions=client.V1Preconditions(
                        uid=target.metadata.uid
                    )
                )
            )

            print(
                f"[RECOVERY STARTED] "
                f"pod={pod_name} | "
                f"reason={anomaly_type}",
                flush=True
            )

            self.last_recovery = time.monotonic()

            self.core_api.create_namespaced_pod_eviction(
                name=pod_name,
                namespace=self.namespace,
                body=eviction
            )

            replacement = self.wait_for_replacement(
                previous_uids,
                target.metadata.uid
            )

            if replacement:

                return (
                    "SUCCESS",
                    f"Replacement pod ready: {replacement}"
                )

            return (
                "TIMEOUT",
                "Eviction accepted but replacement not verified"
            )

        except ApiException as error:

            if error.status == 429:
                return "SKIPPED", "Eviction blocked by Kubernetes"

            return "FAILED", f"Kubernetes API status: {error.status}"

        except Exception as error:

            return "FAILED", str(error)

    def wait_for_replacement(
        self,
        previous_uids,
        target_uid,
        timeout=120
    ):

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            pods = self.get_application_pods()

            target_exists = any(
                pod.metadata.uid == target_uid
                for pod in pods
            )

            for pod in pods:

                if (
                    pod.metadata.uid not in previous_uids
                    and self.is_ready(pod)
                    and not target_exists
                    and self.deployment_is_stable()
                ):

                    print(
                        f"[RECOVERY SUCCESS] "
                        f"replacement={pod.metadata.name}",
                        flush=True
                    )

                    return pod.metadata.name

            time.sleep(3)

        return None
    