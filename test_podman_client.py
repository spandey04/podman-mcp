import asyncio
from fastmcp import Client


async def main():
    async with Client("podman_mcp.py") as client:

        # Call podman_run tool
        result = await client.call_tool(
            "podman_run", {"image": "alpine", "name": "test_container"}
        )
        print(result.data)


asyncio.run(main())
