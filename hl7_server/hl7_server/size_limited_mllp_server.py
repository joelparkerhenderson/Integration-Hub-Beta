import logging
import threading
from typing import Any, Optional

from event_logger_lib.event_logger import EventLogger
from hl7apy.mllp import MLLPServer

from hl7_server.size_limited_mllp_request_handler import SizeLimitedMLLPRequestHandler

logger = logging.getLogger(__name__)

DEFAULT_MAX_CONNECTIONS = 100
DEFAULT_CONNECTION_DEADLINE_SECONDS = 30.0


class SizeLimitedMLLPServer(MLLPServer):

    def __init__(
        self,
        host: str,
        port: int,
        handlers: dict[str, Any],
        max_message_size_bytes: int,
        event_logger: Optional[EventLogger] = None,
        timeout: int = 10,
        max_connections: int = DEFAULT_MAX_CONNECTIONS,
        connection_deadline_seconds: float = DEFAULT_CONNECTION_DEADLINE_SECONDS,
    ) -> None:
        self.max_message_size_bytes = max_message_size_bytes
        self.event_logger = event_logger

        # DoS hardening. The base server is a threading TCP server with a
        # per-recv timeout only; a slow/"trickle" client could otherwise hold a
        # thread and buffer open indefinitely, and unbounded concurrent
        # connections could exhaust the thread pool. These bound both.
        self.max_connections = max_connections
        # Read by the request handler as an absolute wall-clock budget for the
        # whole message read, independent of the per-recv socket timeout.
        self.connection_deadline_seconds = connection_deadline_seconds
        self._connection_semaphore = threading.BoundedSemaphore(max_connections)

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
            f"max concurrent connections: {max_connections}, "
            f"connection deadline: {connection_deadline_seconds}s"
        )

    def process_request(self, request: Any, client_address: Any) -> None:
        """Reject new connections once the concurrency cap is reached.

        Acquired here (in the accept loop) before a worker thread is spawned,
        and released in `process_request_thread` when the connection finishes.
        """
        if not self._connection_semaphore.acquire(blocking=False):
            logger.warning(
                "Max concurrent MLLP connections (%s) reached; rejecting %s",
                self.max_connections,
                client_address,
            )
            self.shutdown_request(request)
            return
        super().process_request(request, client_address)

    def process_request_thread(self, request: Any, client_address: Any) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._connection_semaphore.release()
