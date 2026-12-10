import logging

from tools import courses, schedule

log = logging.getLogger(__name__)

DAYS = {
    "monday": "Monday", "lundi": "Monday",
    "tuesday": "Tuesday", "mardi": "Tuesday",
    "wednesday": "Wednesday", "mercredi": "Wednesday",
    "thursday": "Thursday", "jeudi": "Thursday",
    "friday": "Friday", "vendredi": "Friday",
}

REQUEST_TOOLS = {
    "course_hours": ["Course_Search", "Calculator"],
    "total_hours": ["Course_Search", "Calculator"],
    "conflicts": ["Schedule_Checker"],
    "report": ["Course_Search", "Calculator", "Schedule_Checker", "Report_Generator"],
}


def hours_steps(name):
    return [
        {"tool": "Course_Search", "args": {"name": name}, "save_as": f"info_{name}"},
        {"tool": "Calculator", "save_as": f"hours_{name}",
         "args": {"op": "multiply",
                  "a": {"from": f"info_{name}", "field": "sessions"},
                  "b": {"from": f"info_{name}", "field": "hours_per_session"}}},
    ]


def total_steps():
    names = list(courses)
    steps = []
    for n in names:
        steps += hours_steps(n)
    prev = f"hours_{names[0]}"
    for i, n in enumerate(names[1:], start=1):
        key = "total_hours" if i == len(names) - 1 else f"sum_{i}"
        steps.append({"tool": "Calculator", "save_as": key,
                      "args": {"op": "add",
                               "a": {"from": prev, "field": "result"},
                               "b": {"from": f"hours_{n}", "field": "result"}}})
        prev = key
    return steps


def conflict_step(day):
    return {"tool": "Schedule_Checker", "args": {"day": day}, "save_as": f"conflicts_{day}"}


def decide(request):
    text = request.lower()
    log.info("decide(%s)", request)
    if "rapport" in text or "report" in text:
        days = sorted({s["day"] for s in schedule})
        steps = total_steps() + [conflict_step(d) for d in days]
        keys = [f"hours_{n}" for n in courses] + ["total_hours"] + [f"conflicts_{d}" for d in days]
        steps.append({"tool": "Report_Generator", "args": {"results": {"collect": keys}}, "save_as": "report"})
        return {"type": "report", "steps": steps}
    if "conflit" in text or "conflict" in text or "chevauch" in text:
        for word, day in DAYS.items():
            if word in text:
                return {"type": "conflicts", "steps": [conflict_step(day)]}
        return {"type": "unknown", "steps": []}
    if any(w in text for w in ("total", "trois", "three", "tous", "all")):
        return {"type": "total_hours", "steps": total_steps()}
    for name in courses:
        if name.lower() in text:
            return {"type": "course_hours", "steps": hours_steps(name)}
    return {"type": "unknown", "steps": []}