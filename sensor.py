import json
import logging
from datetime import datetime, timezone

from ocr import extract_schedule

log = logging.getLogger(__name__)

MEASURES = {"room": "Room A12", "occupancy": 34, "capacity": 30, "co2_ppm": 1250, "co2_threshold": 1000,
            "noise_db": 76, "projector": "OFF"}
NOISE_LIMIT = 70


def classroom_sensor_agent(m):
    log.info("Classroom Sensor Agent: reading simulated measures %s", m)
    findings = []
    if m["occupancy"] > m["capacity"]:
        findings.append(f"over capacity ({m['occupancy']}/{m['capacity']})")
    if m["co2_ppm"] > m["co2_threshold"]:
        findings.append(f"CO2 too high ({m['co2_ppm']} ppm > {m['co2_threshold']})")
    if m["noise_db"] > NOISE_LIMIT:
        findings.append(f"noise high ({m['noise_db']} dB)")
    if m["projector"] == "OFF":
        findings.append("projector OFF during a session")
    return {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": "simulated classroom sensors", "measures": m, "findings": findings}


def current_course(slots, day, hour):
    for s in slots:
        if s["day"] == day and s["start"] is not None and s["start"] <= hour and (s["end"] is None or hour < s["end"]):
            return s
    return None


def contextual_alert(finding, slots, day, hour):
    course = current_course(slots, day, hour)
    context = f"{course['course']} ({day} {course['start']}-{course['end']}, source: OCR provisional)" if course else "no course found in OCR planning"
    return {"alert": f"{finding['measures']['room']} - {day} {hour}h - {context}: " + "; ".join(finding["findings"]),
            "proposed_actions": ["ventilate the room", "move the group to a larger room", "check the projector"],
            "status": "awaiting approval of the program manager",
            "physical_command_sent": False}


def save_to_shared_memory(key, value):
    try:
        with open("memory.json", encoding="utf-8") as f:
            memory = json.load(f)
    except FileNotFoundError:
        memory = {}
    memory[key] = value
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)
    log.info("Shared memory updated: %s", key)


if __name__ == "__main__":
    log.info("Start: perception-action loop")
    try:
        finding = classroom_sensor_agent(MEASURES)
        save_to_shared_memory("classroom_sensor", finding)
        slots = extract_schedule("planning.png")["slots"]
        alert = contextual_alert(finding, slots, "Monday", 10)
        save_to_shared_memory("contextual_alert", alert)
        log.info("Alert: %s", alert)
    except Exception:
        log.exception("Error")
    log.info("End")