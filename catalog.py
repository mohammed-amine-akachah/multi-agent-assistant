import logging

from tools import course_search, calculator, schedule_checker, report_generator

log = logging.getLogger(__name__)

catalog = {
    "Course_Search": {
        "description": "Search the information of a course from its name",
        "parameters": {"name": "str"},
        "returns": "dict",
        "function": course_search,
    },
    "Calculator": {
        "description": "Perform add, multiply or divide on two numbers",
        "parameters": {"op": "str", "a": "float", "b": "float"},
        "returns": "dict",
        "function": calculator,
    },
    "Schedule_Checker": {
        "description": "Detect overlapping courses on a given day",
        "parameters": {"day": "str"},
        "returns": "dict",
        "function": schedule_checker,
    },
    "Report_Generator": {
        "description": "Generate a report from the results obtained",
        "parameters": {"results": "dict"},
        "returns": "dict",
        "function": report_generator,
    },
}


def list_tools():
    log.info("list_tools()")
    return {n: t["description"] for n, t in catalog.items()}


def get_tool(name):
    log.info("get_tool(%s)", name)
    return catalog.get(name)