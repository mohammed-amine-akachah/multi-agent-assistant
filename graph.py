import logging
import operator
import uuid
from typing import Annotated, TypedDict

from langgraph.graph import StateGraph, START, END

from tools import course_search, calculator, schedule_checker, report_generator
from search_tool import rechercher_documents
from contract_net import award

log = logging.getLogger(__name__)

COURSES = ["AI Agentic", "Machine Learning", "Deep Learning"]
DAYS = ["Monday", "Tuesday"]


def merge(a, b):
    return {**a, **b}


class State(TypedDict):
    session_id: str
    request: str
    image: str | None
    tasks: Annotated[dict, merge]
    results: Annotated[dict, merge]
    trace: Annotated[list, operator.add]


def done(task_id, agent, data, evidence, status="done"):
    log.info("Result %s from %s: %s", task_id, agent, status)
    return {"tasks": {task_id: {"agent": agent, "status": status}},
            "results": {task_id: {"status": status, "evidence": evidence, "data": data}}}


def supervisor(state):
    log.info("Supervisor: decomposing request")
    tasks = {"T-doc": {"agent": "Document Agent", "status": "pending"},
             "T-hours": {"agent": "Planning & Course Agent", "status": "pending"},
             "T-conflicts": {"agent": "Planning & Course Agent", "status": "pending"}}
    trace = [{"handoff": "Supervisor -> Document Agent", "mechanism": "handoff"}]
    if state.get("image"):
        contract = award("extract schedule from scanned image", {"ocr", "structuring"})
        tasks["T-ocr"] = {"agent": contract["selected"], "status": "pending"}
        trace += [{"contract_net": contract}, {"handoff": "Supervisor -> Multimodal / OCR Agent", "mechanism": "handoff"}]
    return {"session_id": state.get("session_id") or str(uuid.uuid4()), "tasks": tasks, "trace": trace}


def route(state):
    nodes = ["planning"]
    if any(w in state["request"].lower() for w in ["document", "support", "information", "bilan"]):
        nodes.append("document")
    if state.get("image"):
        nodes.append("ocr")
    log.info("Supervisor routes to: %s", nodes)
    return nodes


def document_agent(state):
    passages = rechercher_documents.invoke({"requete": "volume horaire agentique"})
    found = passages != "aucun passage"
    return done("T-doc", "Document Agent", passages, "module documents" if found else "none",
                "done" if found else "not_found")


def planning_agent(state):
    hours = {}
    for c in COURSES:
        info = course_search(c)
        hours[c] = calculator("multiply", info["sessions"], info["hours_per_session"])["result"]
    total = 0
    for h in hours.values():
        total = calculator("add", total, h)["result"]
    conflicts = {d: schedule_checker(d)["conflicts"] for d in DAYS}
    out = done("T-hours", "Planning & Course Agent", {"hours": hours, "total": total}, "structured data (Course_Search, Calculator)")
    out2 = done("T-conflicts", "Planning & Course Agent", conflicts, "structured data (Schedule_Checker)")
    return {"tasks": {**out["tasks"], **out2["tasks"]}, "results": {**out["results"], **out2["results"]}}


def ocr_agent(state):
    return done("T-ocr", "Multimodal / OCR Agent", None, "image", "not_implemented")


def validation_agent(results):
    missing = [t for t, r in results.items() if r["status"] != "done"]
    return {"incomplete": missing}


def consolidate(state):
    log.info("Supervisor: collecting results, calling Validation Agent")
    check = validation_agent(state["results"])
    return {"results": {"T-validation": {"status": "done", "evidence": "all task results", "data": check}},
            "tasks": {"T-validation": {"agent": "Validation Agent", "status": "done"}},
            "trace": [{"call": "Supervisor -> Validation Agent", "mechanism": "agent-as-a-tool"}]}


def reporter(state):
    r = state["results"]
    report = report_generator({
        "session": state["session_id"],
        "hours": r["T-hours"]["data"],
        "conflicts": r["T-conflicts"]["data"],
        "documents": r.get("T-doc", {}).get("data"),
        "validation": r["T-validation"]["data"],
    })["report"]
    return {"results": {"T-report": {"status": "done", "evidence": "Report_Generator", "data": report}},
            "tasks": {"T-report": {"agent": "Reporter Agent", "status": "done"}}}


def build():
    g = StateGraph(State)
    g.add_node("supervisor", supervisor)
    g.add_node("document", document_agent)
    g.add_node("planning", planning_agent)
    g.add_node("ocr", ocr_agent)
    g.add_node("consolidate", consolidate)
    g.add_node("reporter", reporter)
    g.add_edge(START, "supervisor")
    g.add_conditional_edges("supervisor", route, ["planning", "document", "ocr"])
    for n in ["planning", "document", "ocr"]:
        g.add_edge(n, "consolidate")
    g.add_edge("consolidate", "reporter")
    g.add_edge("reporter", END)
    return g.compile()


if __name__ == "__main__":
    log.info("Start: multi-agent run")
    final = build().invoke({"request": "Préparez un bilan pédagogique à partir des documents du module",
                            "image": "planning.png", "tasks": {}, "results": {}, "trace": []})
    for t, s in final["tasks"].items():
        log.info("Task %s: %s", t, s)
    for item in final["trace"]:
        log.info("Trace: %s", item)
    print(final["results"]["T-report"]["data"])
    log.info("End")