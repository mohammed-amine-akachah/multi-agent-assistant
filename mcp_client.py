import asyncio
import logging
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler("app.log", encoding="utf-8"), logging.StreamHandler()],
)
log = logging.getLogger(__name__)


async def main():
    server = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            log.info("MCP tools exposed: %s", [t.name for t in tools.tools])
            for day in ["Monday", "Tuesday"]:
                r = await session.call_tool("check_schedule", {"day": day})
                log.info("MCP check_schedule(%s) -> %s", day, r.content[0].text)


if __name__ == "__main__":
    log.info("Start: MCP client")
    asyncio.run(main())
    log.info("End")