import json
import logging
import operator
import re
import uuid
from typing import Annotated, TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from tools import course_search, calculator, schedule_checker, report_generator, schedule
from search_tool import rechercher_documents
from contract_net import award
from messages import message, reply
from ocr import extract_schedule

log = logging.getLogger(__name__)

COURSES = ["AI Agentic", "Machine Learning", "Deep Learning"]
DAYS = ["Monday", "Tuesday"]
MAX_RETRIES = 2
SUP = "Supervisor"


def merge(a, b):
    return {**a, **b}


class State(TypedDict):
    session_id: str
    request: str
    image: str | None
    query: str | None
    unavailable: list
    tasks: Annotated[dict, merge]
    results: Annotated[dict, merge]
    trace: Annotated[list, operator.add]
    messages: Annotated[list, operator.add]


def result(task_id, agent, data, evidence, status="done"):
    log.info("Result %s from %s: %s", task_id, agent, status)
    return {"tasks": {task_id: {"agent": agent, "status": status}},
            "results": {task_id: {"status": status, "evidence": evidence, "data": data}}}


def guarded(agent, task_ids, fn):
    def node(state):
        msgs = []
        for attempt in range(1, MAX_RETRIES + 1):
            req = message(SUP, agent, "REQUEST", state["session_id"], {"tasks": task_ids, "attempt": attempt})
            if agent in state.get("unavailable", []):
                log.warning("%s unavailable (attempt %d/%d)", agent, attempt, MAX_RETRIES)
                msgs += [req, reply(req, "FAILURE", None, status="error", error="agent unavailable")]
                if attempt == MAX_RETRIES:
                    log.error("Escalation: %s failed %d times", agent, MAX_RETRIES)
                    out = {"tasks": {}, "results": {}, "messages": msgs}
                    for t in task_ids:
                        out["tasks"][t] = {"agent": agent, "status": "escalated"}
                        out["results"][t] = {"status": "escalated", "evidence": "none", "data": None}
                    out["trace"] = [{"escalation": agent, "decision": "human review required"}]
                    return out
                continue
            out = fn(state)
            out["messages"] = msgs + [req, reply(req, "INFORM", {t: out["results"][t]["status"] for t in task_ids})]
            return out
    return node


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
    return {"tasks": tasks, "trace": trace}


def route(state):
    nodes = ["planning"]
    if any(w in state["request"].lower() for w in ["document", "support", "information", "bilan", "report", "teaching", "course"]):
        nodes.append("document")
    if state.get("image"):
        nodes.append("ocr")
    log.info("Supervisor routes to: %s", nodes)
    return nodes


def document_agent(state):
    passages = rechercher_documents.invoke({"requete": state.get("query") or "volume horaire agentique"})
    found = passages != "aucun passage"
    return result("T-doc", "Document Agent", passages, "module documents" if found else "none",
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
    a = result("T-hours", "Planning & Course Agent", {"hours": hours, "total": total}, "structured data (Course_Search, Calculator)")
    b = result("T-conflicts", "Planning & Course Agent", conflicts, "structured data (Schedule_Checker)")
    return {"tasks": {**a["tasks"], **b["tasks"]}, "results": {**a["results"], **b["results"]}}


def ocr_agent(state):
    try:
        data = extract_schedule(state["image"])
    except Exception as e:
        log.exception("OCR failed")
        return result("T-ocr", "Multimodal / OCR Agent", {"error": str(e)}, state["image"], "error")
    data["source"] = f"{state['image']} (provisional schedule, not validated)"
    return result("T-ocr", "Multimodal / OCR Agent", data, data["source"])


def compare_slots(ocr_slots):
    rows = []
    for s in schedule:
        o = next((x for x in ocr_slots if x["course"] == s["course"] and x["day"] == s["day"]), None)
        row = {"item": f"{s['course']} - {s['day']}", "base": [s["start"], s["end"]], "base_source": "structured base"}
        if o is None:
            row["decision"] = "missing in OCR - manual check"
        else:
            row["ocr"] = [o["start"], o["end"]]
            row["ocr_source"] = "image/OCR (provisional)"
            if o.get("uncertain") or None in row["ocr"]:
                row["decision"] = f"unknown in OCR ({o.get('uncertain')}) - manual check"
            elif row["ocr"] != row["base"]:
                row["decision"] = "divergence - human validation required"
            else:
                row["decision"] = "match"
        rows.append(row)
    return rows


def compare_documents(doc_text, hours):
    m = re.search(r"(\d+) séances de (\d+) heures", doc_text or "")
    if not m or not hours:
        return []
    doc_hours = int(m.group(1)) * int(m.group(2))
    base = hours["hours"]["AI Agentic"]
    decision = "match" if doc_hours == base else "divergence - human validation required"
    return [{"item": "AI Agentic - hours", "base": base, "base_source": "structured base",
             "document": doc_hours, "document_source": "descriptif_module.txt", "decision": decision}]


def validation_agent(results):
    log.info("Validation Agent: late fusion of sources")
    incomplete = [t for t, r in results.items() if r["status"] != "done"]
    ocr = results.get("T-ocr", {}).get("data") or {}
    divergences = compare_slots(ocr.get("slots", [])) if ocr.get("slots") else []
    divergences += compare_documents(results.get("T-doc", {}).get("data"), results.get("T-hours", {}).get("data"))
    pending = [d["item"] for d in divergences if d["decision"] != "match"]
    for d in divergences:
        log.info("Comparison: %s", d)
    return {"fusion": "late (each source analysed by its agent, compared at decision level)",
            "incomplete": incomplete,
            "conflicts_structured": results.get("T-conflicts", {}).get("data"),
            "divergences": divergences,
            "pending_human_validation": pending,
            "official_schedule_modified": False}


def consolidate(state):
    log.info("Supervisor: collecting results, calling Validation Agent")
    req = message(SUP, "Validation Agent", "REQUEST", state["session_id"],
                  {"task": "compare sources", "inputs": list(state["results"])})
    check = validation_agent(state["results"])
    return {"results": {"T-validation": {"status": "done", "evidence": "all task results", "data": check}},
            "tasks": {"T-validation": {"agent": "Validation Agent", "status": "done"}},
            "messages": [req, reply(req, "INFORM", check)],
            "trace": [{"call": "Supervisor -> Validation Agent", "mechanism": "agent-as-a-tool"}]}


def reporter(state):
    r = state["results"]
    v = r["T-validation"]["data"]
    ocr = r.get("T-ocr", {}).get("data") or {}
    report = report_generator({
        "session": state["session_id"],
        "request": state["request"],
        "agents": sorted({t["agent"] for t in state["tasks"].values() if t["agent"]}),
        "hours": r.get("T-hours", {}).get("data"),
        "conflicts (structured source)": v["conflicts_structured"],
        "OCR slots (provisional)": ocr.get("slots"),
        "divergences between sources": v["divergences"],
        "incomplete or failed tasks": v["incomplete"],
        "awaiting human approval": v["pending_human_validation"],
        "official schedule modified": v["official_schedule_modified"],
    })["report"]
    return {"results": {"T-report": {"status": "done", "evidence": "Report_Generator", "data": report}},
            "tasks": {"T-report": {"agent": "Reporter Agent", "status": "done"}}}


def build():
    g = StateGraph(State)
    g.add_node("supervisor", supervisor)
    g.add_node("document", guarded("Document Agent", ["T-doc"], document_agent))
    g.add_node("planning", guarded("Planning & Course Agent", ["T-hours", "T-conflicts"], planning_agent))
    g.add_node("ocr", guarded("Multimodal / OCR Agent", ["T-ocr"], ocr_agent))
    g.add_node("consolidate", consolidate)
    g.add_node("reporter", reporter)
    g.add_edge(START, "supervisor")
    g.add_conditional_edges("supervisor", route, ["planning", "document", "ocr"])
    for n in ["planning", "document", "ocr"]:
        g.add_edge(n, "consolidate")
    g.add_edge("consolidate", "reporter")
    g.add_edge("reporter", END)
    return g.compile(checkpointer=MemorySaver())


def save_memory(final):
    summary = {"session_id": final["session_id"], "request": final["request"],
               "tasks": final["tasks"], "validation": final["results"]["T-validation"]["data"]}
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    log.info("Persistent memory saved (summary only)")


def run(request, image=None, unavailable=None, query=None):
    sid = str(uuid.uuid4())[:8]
    log.info("Start session %s: %s", sid, request)
    final = build().invoke({"session_id": sid, "request": request, "image": image, "query": query, "unavailable": unavailable or [],
                            "tasks": {}, "results": {}, "trace": [], "messages": []},
                           config={"configurable": {"thread_id": sid}})
    for t, s in final["tasks"].items():
        log.info("Task %s: %s", t, s)
    for m in final["messages"]:
        log.info("Message: %s", m)
    for item in final["trace"]:
        log.info("Trace: %s", item)
    save_memory(final)
    return final


if __name__ == "__main__":
    log.info("Start: multi-agent run")
    final = run("Préparez un bilan pédagogique à partir des documents du module", image="planning.png")
    print(final["results"]["T-report"]["data"])
    log.info("##### Failure test: Document Agent unavailable")
    final = run("Préparez un bilan pédagogique à partir des documents du module", unavailable=["Document Agent"])
    print(final["results"]["T-report"]["data"])
    log.info("End")
