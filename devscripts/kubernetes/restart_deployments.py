#!/usr/bin/env python3
"""
Restart all deployments in a Kubernetes namespace.
Useful for applying configuration changes or troubleshooting.
"""

import subprocess
from typing import Optional, List
import typer

app = typer.Typer()


def run_kubectl(cmd: List[str]) -> tuple[bool, str, str]:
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


def get_deployments(namespace: str) -> List[str]:
    """Get list of deployments in namespace."""
    success, stdout, stderr = run_kubectl([
        "get", "deployments",
        "-n", namespace,
        "-o", "jsonpath={.items[*].metadata.name}"
    ])

    if not success:
        return []

    deployments = stdout.strip().split()
    return [d for d in deployments if d]


@app.command()
def main(
    namespace: str = typer.Argument(
        ...,
        help="Kubernetes namespace"
    ),
    deployment: Optional[str] = typer.Option(
        None,
        "--deployment",
        "-d",
        help="Specific deployment to restart (default: all deployments)"
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Skip confirmation prompt"
    )
):
    """
    Restart Kubernetes deployments.

    Examples:
        # Restart all deployments in namespace
        devscripts k8s restart-deployments production

        # Restart specific deployment
        devscripts k8s restart-deployments production --deployment api-service

        # Restart without confirmation
        devscripts k8s restart-deployments staging --force
    """
    # Get deployments to restart
    if deployment:
        deployments = [deployment]
    else:
        typer.echo(f"Fetching deployments in namespace '{namespace}'...")
        deployments = get_deployments(namespace)

        if not deployments:
            typer.echo(f"No deployments found in namespace '{namespace}'", err=True)
            raise typer.Exit(1)

    # Confirm
    if not force:
        typer.echo(f"\n⚠️  This will restart {len(deployments)} deployment(s) in '{namespace}':")
        for dep in deployments:
            typer.echo(f"  - {dep}")
        typer.echo()

        confirm = typer.confirm("Are you sure you want to proceed?")
        if not confirm:
            typer.echo("Restart cancelled")
            raise typer.Exit(0)

    # Restart deployments
    typer.echo(f"\n🔄 Restarting deployments...\n")

    results = []
    for dep in deployments:
        typer.echo(f"Restarting {dep}...", nl=False)

        success, stdout, stderr = run_kubectl([
            "rollout", "restart",
            f"deployment/{dep}",
            "-n", namespace
        ])

        if success:
            typer.echo(" ✓")
            results.append((dep, True, "Success"))
        else:
            typer.echo(f" ✗\n  Error: {stderr}")
            results.append((dep, False, stderr))

    # Summary
    success_count = sum(1 for _, success, _ in results if success)
    fail_count = len(results) - success_count

    typer.echo(f"\n{'='*50}")
    typer.echo(f"Summary: {success_count} successful, {fail_count} failed")
    typer.echo(f"{'='*50}")

    if fail_count > 0:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
