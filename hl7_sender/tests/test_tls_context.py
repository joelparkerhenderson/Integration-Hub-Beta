import ssl
import unittest
from unittest.mock import patch

from hl7_sender.hl7_sender_client import build_client_tls_context


class TestClientTlsContext(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    def test_disabled_returns_none(self) -> None:
        self.assertIsNone(build_client_tls_context())

    @patch.dict("os.environ", {"HL7_MLLP_TLS_ENABLED": "true"}, clear=True)
    def test_enabled_verifies_server_certificate(self) -> None:
        context = build_client_tls_context()
        assert context is not None
        # A secure outbound context verifies the peer and checks the hostname.
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)


if __name__ == "__main__":
    unittest.main()
