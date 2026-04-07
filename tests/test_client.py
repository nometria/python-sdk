"""Tests for the Nometria Python SDK client."""
import os
import sys
import unittest

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from nometria import NometriaClient, __version__
from nometria.client import NometriaError


class TestNometriaSDK(unittest.TestCase):

    def test_version(self):
        self.assertEqual(__version__, "0.1.0")

    def test_import(self):
        from nometria import NometriaClient
        self.assertTrue(callable(NometriaClient))

    def test_error_without_key(self):
        # Ensure env var is not set
        os.environ.pop("NOMETRIA_API_KEY", None)
        os.environ.pop("NOMETRIA_TOKEN", None)
        with self.assertRaises(NometriaError) as ctx:
            NometriaClient()
        self.assertIn("No API key", str(ctx.exception))

    def test_client_with_key(self):
        client = NometriaClient("nometria_sk_test123")
        self.assertEqual(client.api_key, "nometria_sk_test123")
        self.assertEqual(client.base_url, "https://app.nometria.com")

    def test_client_with_env_var(self):
        os.environ["NOMETRIA_API_KEY"] = "nometria_sk_env"
        try:
            client = NometriaClient()
            self.assertEqual(client.api_key, "nometria_sk_env")
        finally:
            del os.environ["NOMETRIA_API_KEY"]

    def test_client_with_token_env_var(self):
        os.environ["NOMETRIA_TOKEN"] = "jwt_token_test"
        try:
            client = NometriaClient()
            self.assertEqual(client.api_key, "jwt_token_test")
        finally:
            del os.environ["NOMETRIA_TOKEN"]

    def test_custom_base_url(self):
        client = NometriaClient("key", base_url="https://custom.example.com/")
        self.assertEqual(client.base_url, "https://custom.example.com")  # trailing slash stripped

    def test_base_url_from_env(self):
        os.environ["NOMETRIA_API_URL"] = "https://staging.nometria.com"
        try:
            client = NometriaClient("key")
            self.assertEqual(client.base_url, "https://staging.nometria.com")
        finally:
            del os.environ["NOMETRIA_API_URL"]

    def test_all_public_methods_exist(self):
        client = NometriaClient("key")
        methods = [
            "list_apps", "status", "deploy", "deploy_new", "preview",
            "list_deployments", "rollback", "start", "stop", "terminate",
            "upgrade", "env_set", "env_list", "env_delete", "add_domain",
            "logs", "scan", "github_push",
        ]
        for method in methods:
            self.assertTrue(hasattr(client, method), f"Missing method: {method}")
            self.assertTrue(callable(getattr(client, method)), f"{method} should be callable")

    def test_nometria_error_has_status(self):
        err = NometriaError("test error", status=404)
        self.assertEqual(err.status, 404)
        self.assertEqual(str(err), "test error")


if __name__ == "__main__":
    unittest.main()
