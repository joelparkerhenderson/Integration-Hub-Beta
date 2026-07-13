import ssl
import unittest
from unittest.mock import patch

from hl7_server.size_limited_mllp_server import build_server_tls_context


class TestServerTlsContext(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    def test_disabled_returns_none(self) -> None:
        self.assertIsNone(build_server_tls_context())

    @patch.dict("os.environ", {"HL7_MLLP_TLS_ENABLED": "true"}, clear=True)
    def test_enabled_without_cert_and_key_raises(self) -> None:
        with self.assertRaises(RuntimeError):
            build_server_tls_context()


if __name__ == "__main__":
    unittest.main()
