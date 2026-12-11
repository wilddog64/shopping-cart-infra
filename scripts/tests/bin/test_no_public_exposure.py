#!/usr/bin/env python3
"""Check the rendered Keycloak and MinIO resources for public exposure."""

from pathlib import Path
import subprocess
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[3]


class PublicExposureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rendered = subprocess.run(
            ["kubectl", "kustomize", "identity/keycloak"],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout
        cls.keycloak = [doc for doc in yaml.safe_load_all(rendered) if doc]
        with (ROOT / "data-layer/minio/service.yaml").open() as stream:
            cls.minio = [doc for doc in yaml.safe_load_all(stream) if doc]

    def test_no_nodeport(self):
        for doc in self.keycloak + self.minio:
            spec = doc.get("spec", {})
            self.assertNotEqual(spec.get("type"), "NodePort", doc.get("metadata"))
            for port in spec.get("ports", []):
                self.assertNotIn("nodePort", port, doc.get("metadata"))

    def test_clusterip_services_remain(self):
        for docs, name, namespace in (
            (self.keycloak, "keycloak", "identity"),
            (self.minio, "minio", "shopping-cart-data"),
        ):
            services = [doc for doc in docs if doc.get("kind") == "Service"
                        and doc.get("metadata", {}).get("name") == name
                        and doc["metadata"].get("namespace") == namespace]
            self.assertEqual(len(services), 1, name)
            self.assertEqual(services[0].get("spec", {}).get("type", "ClusterIP"), "ClusterIP")

    def test_keycloak_metrics_off_health_on(self):
        configs = [doc for doc in self.keycloak if doc.get("kind") == "ConfigMap"
                   and "KC_METRICS_ENABLED" in doc.get("data", {})]
        self.assertEqual(len(configs), 1)
        self.assertEqual(configs[0]["data"].get("KC_METRICS_ENABLED"), "false")
        self.assertEqual(configs[0]["data"].get("KC_HEALTH_ENABLED"), "true")

    def test_keycloak_no_scrape_annotations(self):
        deployments = [doc for doc in self.keycloak if doc.get("kind") == "Deployment"
                       and doc.get("metadata", {}).get("name") == "keycloak"]
        self.assertEqual(len(deployments), 1)
        annotations = deployments[0]["spec"]["template"]["metadata"].get("annotations", {})
        for key in ("prometheus.io/scrape", "prometheus.io/port", "prometheus.io/path"):
            self.assertNotIn(key, annotations)


if __name__ == "__main__":
    unittest.main()
