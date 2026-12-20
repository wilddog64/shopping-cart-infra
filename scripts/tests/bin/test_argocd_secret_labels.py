#!/usr/bin/env python3
"""Keep the Argo CD ExternalSecret contract and chart labels aligned."""

from pathlib import Path
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[3]
SECRET_PATH = ROOT / "argocd/config/argocd-secret.yaml"


class ArgocdSecretLabelsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with SECRET_PATH.open() as stream:
            cls.secret = yaml.safe_load(stream)

    def test_template_labels_match_argocd_chart(self):
        labels = self.secret["spec"]["target"]["template"]["metadata"]["labels"]
        self.assertEqual(labels, {
            "app.kubernetes.io/name": "argocd-secret",
            "app.kubernetes.io/instance": "argocd",
            "app.kubernetes.io/component": "server",
            "app.kubernetes.io/part-of": "argocd",
        })

    def test_external_secret_contract_is_preserved(self):
        self.assertEqual(self.secret["metadata"]["name"], "argocd-oidc-secret")
        self.assertEqual(self.secret["metadata"]["namespace"], "cicd")
        self.assertEqual(self.secret["metadata"]["labels"], {
            "app.kubernetes.io/name": "argocd-oidc-secret",
            "app.kubernetes.io/part-of": "argocd",
        })
        self.assertEqual(self.secret["spec"]["secretStoreRef"], {
            "name": "vault-backend",
            "kind": "ClusterSecretStore",
        })
        self.assertEqual(self.secret["spec"]["refreshInterval"], "15m")
        self.assertEqual(self.secret["spec"]["target"]["name"], "argocd-secret")
        self.assertEqual(self.secret["spec"]["target"]["creationPolicy"], "Merge")
        self.assertEqual(self.secret["spec"]["data"], [{
            "secretKey": "oidc.keycloak.clientSecret",
            "remoteRef": {
                "key": "secret/data/keycloak/clients",
                "property": "argocd_client_secret",
            },
        }])


if __name__ == "__main__":
    unittest.main()
