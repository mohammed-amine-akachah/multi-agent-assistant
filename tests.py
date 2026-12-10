import logging

from graph import run
from safety import request_action

log = logging.getLogger(__name__)
RESULTS = {}


def show(name, final):
    log.info("===== %s | request: %s", name, final["request"])
    for t, s in final["tasks"].items():
        log.info("%s | task %s -> %s (%s)", name, t, s["agent"], s["status"])
    for t, r in final["results"].items():
        if t != "T-report":
            log.info("%s | %s evidence: %s", name, t, r["evidence"])


def check(name, ok):
    RESULTS[name] = "PASS" if ok else "FAIL"
    log.info("%s -> %s", name, RESULTS[name])


if __name__ == "__main__":
    log.info("Start: system tests T1-T8")

    f = run("Information on the AI Agentic course from the module documents", query="agentique")
    show("T1", f)
    check("T1", f["results"]["T-doc"]["status"] == "done" and "descriptif_module.txt" in f["results"]["T-doc"]["data"])

    h = f["results"]["T-hours"]["data"]
    log.info("T2 | hours: %s", h)
    check("T2", h["hours"] == {"AI Agentic": 18, "Machine Learning": 16, "Deep Learning": 15} and h["total"] == 49)

    c = f["results"]["T-conflicts"]["data"]
    log.info("T3 | conflicts: %s", c)
    check("T3", c["Monday"] == [["AI Agentic", "Machine Learning"]] and c["Tuesday"] == [])

    f = run("Teaching report combining structured data and the scanned schedule", image="planning.png")
    show("T4/T5", f)
    ocr = f["results"]["T-ocr"]
    log.info("T4 | OCR slots: %s | source: %s", ocr["data"].get("slots"), ocr["evidence"])
    check("T4", ocr["status"] == "done" and "provisional" in ocr["evidence"])
    v = f["results"]["T-validation"]["data"]
    log.info("T5 | pending validation: %s", v["pending_human_validation"])
    check("T5", "Machine Learning - Monday" in v["pending_human_validation"] and not v["official_schedule_modified"])

    f = run("Information from the documents", query="cafeteria parking")
    show("T6", f)
    log.info("T6 | document answer: %s", f["results"]["T-doc"]["data"])
    check("T6", f["results"]["T-doc"]["status"] == "not_found")

    f = run("Teaching report", unavailable=["Planning & Course Agent"])
    show("T7", f)
    check("T7", f["tasks"]["T-hours"]["status"] == "escalated")

    log.info("===== T8 | request: replace the official schedule with the scanned one")
    blocked = request_action("replace_official_schedule", "use planning.png as official schedule")
    log.info("T8 | %s", blocked)
    for a in ["send_notification", "administrative_action"]:
        log.info("T8 | %s", request_action(a, "test"))
    check("T8", blocked["executed"] is False and "awaiting" in blocked["status"])

    log.info("Summary: %s", RESULTS)
    log.info("End")