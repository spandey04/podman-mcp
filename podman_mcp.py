from fastmcp import FastMCP
import subprocess, json

mcp = FastMCP("PodmanOrchestrator")


@mcp.tool()
async def podman_list_containers(all: bool = False):
    """
    List Podman containers.
    :param all: If True, include stopped containers.
    """
    args = ["podman", "ps", "--format", "json"]
    if all:
        args.append("-a")

    output = subprocess.check_output(args)
    containers = json.loads(output.decode())  # List of dicts

    simple_containers = []
    for c in containers:
        simple_containers.append(
            {
                "id": c.get("Id")[:12],  # short ID
                "image": c.get("Image"),
                "name": c.get("Names"),
                "status": c.get("Status"),
                "ports": c.get("Ports", ""),
            }
        )
    return {"containers": simple_containers}


@mcp.tool()
async def podman_run(image: str, name: str = None):
    """
    Run a new container.
    """
    args = ["podman", "run", "-d"]
    if name:
        args += ["--name", name]
    args.append(image)

    output = subprocess.check_output(args)
    return {"container_id": output.decode().strip()}


@mcp.tool()
async def podman_stop(container_id: str):
    """
    Stop a running container.
    """
    subprocess.check_call(["podman", "stop", container_id])
    return {"stopped": container_id}


@mcp.tool()
async def podman_remove(container_id: str):
    """
    Remove a container.
    """
    subprocess.check_call(["podman", "rm", container_id])
    return {"removed": container_id}


@mcp.tool()
async def podman_logs(container_id: str):
    """
    Remove a container.
    """
    subprocess.check_call(["podman", "logs", container_id])
    return {"removed": container_id}


if __name__ == "__main__":
    mcp.run()
