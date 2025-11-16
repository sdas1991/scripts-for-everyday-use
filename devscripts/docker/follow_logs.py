#!/usr/bin/env python3
"""
Follow logs from multiple Docker containers simultaneously.
Great for debugging multi-container applications.
"""

import subprocess
import sys
from typing import Optional, List
import typer
import threading

app = typer.Typer()


def get_containers(pattern: Optional[str] = None, all_containers: bool = False) -> List[tuple[str, str]]:
    """
    Get list of containers.

    Args:
        pattern: Filter containers by name pattern
        all_containers: Include stopped containers

    Returns:
        List of (container_id, container_name) tuples
    """
    cmd = ["docker", "ps", "--format", "{{.ID}}\\t{{.Names}}"]

    if all_containers:
        cmd.append("-a")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

        if result.returncode != 0:
            return []

        containers = []
        for line in result.stdout.strip().split('\n'):
            if not line:
                continue

            parts = line.split('\t')
            if len(parts) == 2:
                container_id, name = parts

                # Filter by pattern if specified
                if pattern and pattern not in name:
                    continue

                containers.append((container_id, name))

        return containers

    except Exception:
        return []


def follow_container_logs(container_id: str, container_name: str, color: str, since: str):
    """
    Follow logs for a single container.

    Args:
        container_id: Container ID
        container_name: Container name for display
        color: ANSI color code
        since: Show logs since (e.g., '10m', '1h')
    """
    cmd = ["docker", "logs", "-f", "--tail", "50"]

    if since:
        cmd.extend(["--since", since])

    cmd.append(container_id)

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        # Read and print logs with container name prefix
        for line in process.stdout:
            # Add color and container name prefix
            prefix = f"{color}[{container_name}]{typer.style('', reset=True)} "
            print(f"{prefix}{line}", end='', flush=True)

    except KeyboardInterrupt:
        pass
    except Exception as e:
        typer.echo(f"\nError following logs for {container_name}: {e}", err=True)


@app.command()
def main(
    pattern: Optional[str] = typer.Argument(
        None,
        help="Filter containers by name pattern"
    ),
    tail: int = typer.Option(
        50,
        "--tail",
        "-n",
        help="Number of lines to show from end of logs"
    ),
    since: Optional[str] = typer.Option(
        None,
        "--since",
        help="Show logs since timestamp (e.g., '10m', '1h', '2023-01-01')"
    ),
    all_containers: bool = typer.Option(
        False,
        "--all",
        "-a",
        help="Include stopped containers"
    )
):
    """
    Follow logs from multiple Docker containers.

    Examples:
        # Follow logs from all running containers
        devscripts docker follow-logs

        # Follow logs from containers matching pattern
        devscripts docker follow-logs api

        # Show logs from last 10 minutes
        devscripts docker follow-logs --since 10m

        # Follow logs from all containers (including stopped)
        devscripts docker follow-logs --all
    """
    # Get containers
    containers = get_containers(pattern, all_containers)

    if not containers:
        if pattern:
            typer.echo(f"No containers found matching '{pattern}'", err=True)
        else:
            typer.echo("No running containers found", err=True)
        raise typer.Exit(1)

    # Colors for different containers
    colors = [
        typer.style("", fg=typer.colors.CYAN),
        typer.style("", fg=typer.colors.GREEN),
        typer.style("", fg=typer.colors.YELLOW),
        typer.style("", fg=typer.colors.MAGENTA),
        typer.style("", fg=typer.colors.BLUE),
        typer.style("", fg=typer.colors.RED),
    ]

    typer.echo(f"\n📋 Following logs from {len(containers)} container(s):\n")

    for i, (container_id, name) in enumerate(containers):
        color = colors[i % len(colors)]
        typer.echo(f"  {color}● {name}{typer.style('', reset=True)}")

    typer.echo(f"\n{'='*60}")
    typer.echo("Press Ctrl+C to stop following logs")
    typer.echo(f"{'='*60}\n")

    # Create threads for each container
    threads = []

    for i, (container_id, name) in enumerate(containers):
        color = colors[i % len(colors)]

        thread = threading.Thread(
            target=follow_container_logs,
            args=(container_id, name, color, since or "")
        )
        thread.daemon = True
        threads.append(thread)
        thread.start()

    # Wait for keyboard interrupt
    try:
        for thread in threads:
            thread.join()
    except KeyboardInterrupt:
        typer.echo("\n\nStopped following logs")


if __name__ == "__main__":
    app()
