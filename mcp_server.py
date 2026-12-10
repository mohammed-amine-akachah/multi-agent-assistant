import logging

from mcp.server.mcpserver import MCPServer

from tools import schedule_checker, course_search

log = logging.getLogger(__name__)
mcp = MCPServer("course-tools")


@mcp.tool()
def check_schedule(day: str) -> dict:
    """Detect overlapping courses on a given day (Monday, Tuesday...)."""
    log.info("MCP call check_schedule(%s)", day)
    return schedule_checker(day)


@mcp.tool()
def search_course(name: str) -> dict:
    """Return sessions, hours per session and level of a course."""
    log.info("MCP call search_course(%s)", name)
    return course_search(name)


if __name__ == "__main__":
    log.info("Start MCP server (stdio)")
    mcp.run()