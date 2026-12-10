import logging

from catalog import list_tools, get_tool
from decision import decide

log = logging.getLogger(__name__)

MAX_ITERATIONS = 15


def resolve(value, memory):
    if isinstance(value, dict) and "from" in value:
        return memory[value["from"]][value["field"]]
    if isinstance(value, dict) and "collect" in value:
        return {k: memory[k] for k in value["collect"]}
    if isinstance(value, dict):
        return {k: resolve(v, memory) for k, v in value.items()}
    return value


def run_agent(request):
    log.info("Start agent: %s", request)
    plan = decide(request)
    if plan["type"] == "unknown":
        log.error("Request not understood")
        return "Request not understood."
    memory = {}
    available = list_tools()
    for i, step in enumerate(plan["steps"]):
        if i >= MAX_ITERATIONS:
            log.error("Iteration limit reached")
            return "Stopped: iteration limit reached."
        if step["tool"] not in available:
            log.error("Unknown tool: %s", step["tool"])
            return f"Unknown tool: {step['tool']}"
        tool = get_tool(step["tool"])
        args = {k: resolve(v, memory) for k, v in step["args"].items()}
        log.info("Step %d: %s %s", i + 1, step["tool"], args)
        result = tool["function"](**args)
        memory[step["save_as"]] = result
        if "error" in result:
            log.error("Tool error: %s", result["error"])
            return f"Error: {result['error']}"
    log.info("End agent")
    return final_answer(plan["type"], memory)


def final_answer(kind, memory):
    if kind == "course_hours":
        key = next(k for k in memory if k.startswith("hours_"))
        return f"{key[6:]} : {memory[key]['result']} hours."
    if kind == "total_hours":
        return f"Total: {memory['total_hours']['result']} hours."
    if kind == "conflicts":
        key = next(k for k in memory if k.startswith("conflicts_"))
        c = memory[key]["conflicts"]
        return f"Conflicts on {key[10:]}: {c}" if c else f"No conflicts on {key[10:]}."
    return memory["report"]["report"]