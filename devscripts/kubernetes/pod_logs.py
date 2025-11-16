#!/usr/bin/env python3
"""
Fetch logs from all pods matching a label selector.
Aggregate logs from multiple pods easily.
"""

import subprocess
from typing import Optional
import typer

app = typer.Typer()


def run_kubectl(cmd: list) -> tuple[bool, str, str]:
    """Run kubectl command and return result."""
    try:
        result = subprocess.run(
            ["kubectl"] + cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)


@app.command()
def main(
    label: str = typer.Argument(
        ...,
        help="Label selector (e.g., 'app=api' or 'env=production,tier=backend')"
    ),
    namespace: str = typer.Option(
        "default",
        "--namespace",
        "-n",
        help="Kubernetes namespace"
    ),
    tail: int = typer.Option(
        100,
        "--tail",
        "-t",
        help="Number of lines to show from end of logs"
    ),
    follow: bool = typer.Option(
        False,
        "--follow",
        "-f",
        help="Follow log output"
    ),
    previous: bool = typer.Option(
        False,
        "--previous",
        "-p",
        help="Show logs from previous container instance"
    ),
    since: Optional[str] = typer.Option(
        None,
        "--since",
        help="Show logs since duration (e.g., '10m', '1h')"
    ),
    container: Optional[str] = typer.Option(
        None,
        "--container",
        "-c",
        help="Specific container name in pods"
    )
):
    """
    Fetch logs from all pods matching a label.

    Examples:
        # Get logs from all pods with label app=api
        devscripts k8s pod-logs "app=api"

        # Follow logs in production namespace
        devscripts k8s pod-logs "app=api" -n production --follow

        # Get logs from last 10 minutes
        devscripts k8s pod-logs "app=worker" --since 10m

        # Get logs from specific container
        devscripts k8s pod-logs "app=api" --container api-server
    """
    # Get pods matching label
    typer.echo(f"Finding pods with label '{label}' in namespace '{namespace}'...\n")

    success, stdout, stderr = run_kubectl([
        "get", "pods",
        "-l", label,
        "-n", namespace,
        "-o", "jsonpath={.items[*].metadata.name}"
    ])

    if not success:
        typer.echo(f"Error getting pods: {stderr}", err=True)
        raise typer.Exit(1)

    pods = stdout.strip().split()

    if not pods:
        typer.echo(f"No pods found with label '{label}'", err=True)
        raise typer.Exit(1)

    typer.echo(f"Found {len(pods)} pod(s):\n")
    for pod in pods:
        typer.echo(f"  - {pod}")

    typer.echo(f"\n{'='*60}\n")

    # Build logs command
    cmd = ["logs", "-l", label, "-n", namespace, f"--tail={tail}"]

    if follow:
        cmd.append("-f")

    if previous:
        cmd.append("--previous")

    if since:
        cmd.append(f"--since={since}")

    if container:
        cmd.extend(["-c", container])

    # Add prefix to show which pod each log line comes from
    cmd.append("--prefix=true")

    # Fetch logs
    try:
        # Run with live output
        result = subprocess.run(
            ["kubectl"] + cmd,
            text=True
        )

        if result.returncode != 0:
            raise typer.Exit(1)

    except KeyboardInterrupt:
        typer.echo("\n\nStopped following logs")


if __name__ == "__main__":
    app()
