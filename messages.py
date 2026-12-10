import logging
import uuid
from datetime import datetime, timezone

log = logging.getLogger(__name__)


def message(sender, receiver, performative, context_id, content, correlation_id=None, status="ok", error=None):
    msg = {
        "message_id": str(uuid.uuid4())[:8],
        "sender": sender,
        "receiver": receiver,
        "performative": performative,
        "context_id": context_id,
        "correlation_id": correlation_id,
        "content": content,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": status,
        "error": error,
    }
    log.info("MSG %s %s -> %s [%s] corr=%s status=%s", msg["message_id"], sender, receiver, performative, correlation_id, status)
    return msg


def reply(request, performative, content, status="ok", error=None):
    return message(request["receiver"], request["sender"], performative, request["context_id"], content,
                   correlation_id=request["message_id"], status=status, error=error)