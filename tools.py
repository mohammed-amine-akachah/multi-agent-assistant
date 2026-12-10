import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler("app.log", encoding="utf-8"), logging.StreamHandler()],
)
log = logging.getLogger(__name__)

courses = {
    "AI Agentic": {"sessions": 6, "hours_per_session": 3, "level": "Master"},
    "Machine Learning": {"sessions": 8, "hours_per_session": 2, "level": "Master"},
    "Deep Learning": {"sessions": 5, "hours_per_session": 3, "level": "Master"},
}

schedule = [
    {"course": "AI Agentic", "day": "Monday", "start": 9, "end": 12},
    {"course": "Machine Learning", "day": "Monday", "start": 10, "end": 12},
    {"course": "Deep Learning", "day": "Tuesday", "start": 14, "end": 17},
]


def course_search(name):
    log.info("course_search(%s)", name)
    info = courses.get(name)
    if info is None:
        log.error("Course not found: %s", name)
        return {"error": f"Course '{name}' not found"}
    return {"course": name, **info}


def calculator(op, a, b):
    log.info("calculator(%s, %s, %s)", op, a, b)
    if op == "add":
        return {"result": a + b}
    if op == "multiply":
        return {"result": a * b}
    if op == "divide":
        if b == 0:
            log.error("Division by zero")
            return {"error": "Division by zero"}
        return {"result": a / b}
    log.error("Unsupported operation: %s", op)
    return {"error": f"Unsupported operation '{op}'"}


def schedule_checker(day):
    log.info("schedule_checker(%s)", day)
    slots = [s for s in schedule if s["day"] == day]
    conflicts = []
    for i in range(len(slots)):
        for j in range(i + 1, len(slots)):
            a, b = slots[i], slots[j]
            if a["start"] < b["end"] and b["start"] < a["end"]:
                conflicts.append([a["course"], b["course"]])
    return {"day": day, "conflicts": conflicts}


def report_generator(results):
    log.info("report_generator(%d items)", len(results))
    lines = ["REPORT"]
    for key, value in results.items():
        lines.append(f"- {key}: {value}")
    return {"report": "\n".join(lines)}