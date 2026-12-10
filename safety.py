import logging

log = logging.getLogger(__name__)

SENSITIVE = {"replace_official_schedule", "send_notification", "administrative_action"}


def request_action(action, proposal, approved_by=None):
    if action in SENSITIVE and not approved_by:
        log.warning("Blocked sensitive action without approval: %s", action)
        return {"action": action, "proposal": proposal, "status": "awaiting explicit approval of the program manager",
                "executed": False}
    log.info("Action %s approved by %s: handed over to the program manager", action, approved_by)
    return {"action": action, "proposal": proposal, "status": f"approved by {approved_by}", "executed": False}