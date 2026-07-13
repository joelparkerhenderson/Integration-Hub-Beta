from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


def _log_message_content_enabled() -> bool:
    """Whether the raw HL7 body may be included in serialised audit events.

    Off by default. HL7 v2 bodies carry patient demographics (PID segment); audit
    events are serialised to JSON and sent onto the message bus, so by default the
    raw body is replaced with a SHA-256 digest and its length. Enable only for
    local debugging against synthetic data, never where real patient data flows.
    """
    return os.getenv("EVENT_LOGGER_LOG_MESSAGE_CONTENT", "false").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


class AuditEventType(Enum):
    MESSAGE_RECEIVED = "MESSAGE_RECEIVED"
    MESSAGE_PROCESSED = "MESSAGE_PROCESSED"
    MESSAGE_SENT = "MESSAGE_SENT"
    MESSAGE_FAILED = "MESSAGE_FAILED"
    VALIDATION_SUCCESS = "VALIDATION_SUCCESS"
    VALIDATION_FAILED = "VALIDATION_FAILED"


@dataclass(frozen=True)
class AuditEvent:
    workflow_id: str
    microservice_id: str
    event_type: AuditEventType
    timestamp: datetime
    message_content: str
    validation_result: Optional[str] = None
    error_details: Optional[str] = None

    def to_dict(self) -> dict:
        result = {
            "workflow_id": self.workflow_id,
            "microservice_id": self.microservice_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "validation_result": self.validation_result,
            "error_details": self.error_details
        }
        if _log_message_content_enabled():
            result["message_content"] = self.message_content
        elif self.message_content is not None:
            content = self.message_content
            content_str = content if isinstance(content, str) else str(content)
            result["message_content_sha256"] = hashlib.sha256(
                content_str.encode("utf-8", errors="replace")
            ).hexdigest()
            result["message_content_length"] = len(content_str)
        return result
