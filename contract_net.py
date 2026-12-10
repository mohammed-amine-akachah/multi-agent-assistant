import logging

log = logging.getLogger(__name__)

BIDS = [
    {"agent": "Document Agent", "cost": 3, "delay": 2, "skills": {"ocr", "text_extraction"}, "available": True},
    {"agent": "Multimodal / OCR Agent", "cost": 5, "delay": 2, "skills": {"ocr", "image_analysis", "structuring"}, "available": True},
    {"agent": "Planning & Course Agent", "cost": 2, "delay": 1, "skills": {"calculation", "schedule_check"}, "available": True},
]


def award(task, required, bids=BIDS):
    log.info("CFP sent: %s (required: %s)", task, sorted(required))
    accepted, refused = [], []
    for bid in bids:
        log.info("PROPOSE from %s: cost=%s delay=%s skills=%s", bid["agent"], bid["cost"], bid["delay"], sorted(bid["skills"]))
        missing = required - bid["skills"]
        if not bid["available"] or missing:
            refused.append({"agent": bid["agent"], "reason": f"missing {sorted(missing)}" if missing else "unavailable"})
        else:
            accepted.append(bid)
    if not accepted:
        log.error("No agent can perform: %s", task)
        return {"task": task, "selected": None, "refused": refused, "reason": "no competent agent"}
    best = min(accepted, key=lambda b: (b["cost"], b["delay"]))
    for bid in accepted:
        if bid is not best:
            refused.append({"agent": bid["agent"], "reason": "higher cost or delay"})
    for r in refused:
        log.info("REJECT-PROPOSAL %s: %s", r["agent"], r["reason"])
    log.info("ACCEPT-PROPOSAL %s", best["agent"])
    return {"task": task, "selected": best["agent"], "refused": refused,
            "reason": "required competence first, then lowest cost and delay"}