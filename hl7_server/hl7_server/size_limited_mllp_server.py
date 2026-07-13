import logging
import os
import ssl
from typing import Any, Optional

from event_logger_lib.event_logger import EventLogger
from hl7apy.mllp import MLLPServer

from hl7_server.size_limited_mllp_request_handler import SizeLimitedMLLPRequestHandler

logger = logging.getLogger(__name__)


def _tls_enabled() -> bool:
    return os.getenv("HL7_MLLP_TLS_ENABLED", "false").strip().lower() in ("1", "true", "yes", "on")


def build_server_tls_context() -> Optional[ssl.SSLContext]:
    """Build the inbound MLLP TLS context, or None when TLS is disabled.

    Inbound MLLP is plaintext by default (unchanged behaviour). When
    HL7_MLLP_TLS_ENABLED is set, the listener terminates TLS so patient data is
    encrypted in transit. HL7_MLLP_TLS_CERT_FILE and HL7_MLLP_TLS_KEY_FILE are
    then required (the server certificate + private key).

    Optional mutual TLS: set HL7_MLLP_TLS_CLIENT_CA_FILE to require and verify a
    client certificate, which also authenticates the sending application at the
    transport layer.
    """
    if not _tls_enabled():
        return None
    cert_file = os.getenv("HL7_MLLP_TLS_CERT_FILE", "").strip()
    key_file = os.getenv("HL7_MLLP_TLS_KEY_FILE", "").strip()
    if not cert_file or not key_file:
        raise RuntimeError(
            "HL7_MLLP_TLS_ENABLED is set but HL7_MLLP_TLS_CERT_FILE / "
            "HL7_MLLP_TLS_KEY_FILE are not both configured."
        )
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(cert_file, key_file)
    client_ca = os.getenv("HL7_MLLP_TLS_CLIENT_CA_FILE", "").strip()
    if client_ca:
        context.load_verify_locations(client_ca)
        context.verify_mode = ssl.CERT_REQUIRED  # mutual TLS: authenticate the sender
    return context


class SizeLimitedMLLPServer(MLLPServer):

    def __init__(
        self,
        host: str,
        port: int,
        handlers: dict[str, Any],
        max_message_size_bytes: int,
        event_logger: Optional[EventLogger] = None,
        timeout: int = 10,
        tls_context: Optional[ssl.SSLContext] = None,
    ) -> None:
        self.max_message_size_bytes = max_message_size_bytes
        self.event_logger = event_logger
        self.tls_context = tls_context

        # Initialize parent class with custom request handler
        super().__init__(
            host=host,
            port=port,
            handlers=handlers,
            timeout=timeout,
            request_handler_class=SizeLimitedMLLPRequestHandler
        )

        logger.info(
            f"MLLP Server initialized on {host}:{port} with message size limit: "
            f"{max_message_size_bytes} bytes ({max_message_size_bytes / 1024 / 1024:.1f}MB), "
            f"TLS {'enabled' if tls_context is not None else 'disabled'}"
        )

    def get_request(self) -> tuple[Any, Any]:
        """Accept a connection, wrapping it in TLS when a context is configured.

        A TLS handshake failure raises ssl.SSLError (an OSError), which the
        socketserver accept loop treats as a dropped connection rather than a
        fatal error, so a bad/plaintext client cannot take the listener down.
        """
        conn, addr = super().get_request()
        if self.tls_context is not None:
            try:
                conn = self.tls_context.wrap_socket(conn, server_side=True)
            except ssl.SSLError:
                logger.warning("TLS handshake failed from %s; dropping connection", addr)
                try:
                    conn.close()
                except OSError:
                    pass
                raise
        return conn, addr
