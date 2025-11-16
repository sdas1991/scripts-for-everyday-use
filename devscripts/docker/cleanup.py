#!/usr/bin/env python3
"""
Stop and remove all Docker containers, networks, and volumes.
Nuclear option for cleaning up your Docker environment.
"""

import subprocess
from typing import Optional
import typer

app = typer.Typer()


def run_docker_command(cmd: list) -> tuple[bool, str, str]:
    """Run a Docker command and return success status with output."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)


@app.command()
def main(
    containers: bool = typer.Option(
        True,
        "--containers/--no-containers",
        help="Stop and remove all containers"
    ),
    volumes: bool = typer.Option(
        True,
        "--volumes/--no-volumes",
        help="Remove all volumes"
    ),
    networks: bool = typer.Option(
        True,
        "--networks/--no-networks",
        help="Remove all custom networks"
    ),
    images: bool = typer.Option(
        False,
        "--images",
        help="Remove all images (use with caution!)"
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Skip confirmation prompt"
    ),
    system_prune: bool = typer.Option(
        False,
        "--system-prune",
        help="Run docker system prune after cleanup"
    )
):
    """
    Clean up Docker containers, volumes, and networks.

    Examples:
        # Full cleanup (containers, volumes, networks)
        devscripts docker cleanup

        # Only remove containers
        devscripts docker cleanup --no-volumes --no-networks

        # Nuclear option: everything including images
        devscripts docker cleanup --images --force

        # Cleanup with system prune
        devscripts docker cleanup --system-prune
    """
    # Build cleanup summary
    cleanup_items = []
    if containers:
        cleanup_items.append("All containers")
    if volumes:
        cleanup_items.append("All volumes")
    if networks:
        cleanup_items.append("All custom networks")
    if images:
        cleanup_items.append("All images")

    if not cleanup_items:
        typer.echo("Nothing to clean up. Enable at least one cleanup option.", err=True)
        raise typer.Exit(1)

    # Confirmation
    if not force:
        typer.echo("⚠️  WARNING: This will remove:")
        for item in cleanup_items:
            typer.echo(f"  - {item}")
        typer.echo()

        confirm = typer.confirm("Are you sure you want to proceed?")
        if not confirm:
            typer.echo("Cleanup cancelled")
            raise typer.Exit(0)

    typer.echo("\n🧹 Starting Docker cleanup...\n")

    # Stop and remove containers
    if containers:
        typer.echo("Stopping all containers...")

        # Get running containers
        success, stdout, stderr = run_docker_command(["docker", "ps", "-q"])

        if success and stdout.strip():
            # Stop running containers
            success, stdout, stderr = run_docker_command(["docker", "stop"] + stdout.strip().split('\n'))
            if success:
                typer.echo("✓ Stopped all running containers")
            else:
                typer.echo(f"✗ Error stopping containers: {stderr}", err=True)

        # Remove all containers
        typer.echo("Removing all containers...")
        success, stdout, stderr = run_docker_command(["docker", "container", "prune", "-f"])

        if success:
            typer.echo("✓ Removed all containers")
        else:
            typer.echo(f"✗ Error removing containers: {stderr}", err=True)

    # Remove volumes
    if volumes:
        typer.echo("\nRemoving all volumes...")
        success, stdout, stderr = run_docker_command(["docker", "volume", "prune", "-f"])

        if success:
            typer.echo("✓ Removed all volumes")
        else:
            typer.echo(f"✗ Error removing volumes: {stderr}", err=True)

    # Remove networks
    if networks:
        typer.echo("\nRemoving all custom networks...")
        success, stdout, stderr = run_docker_command(["docker", "network", "prune", "-f"])

        if success:
            typer.echo("✓ Removed all custom networks")
        else:
            typer.echo(f"✗ Error removing networks: {stderr}", err=True)

    # Remove images
    if images:
        typer.echo("\n⚠️  Removing all images...")
        success, stdout, stderr = run_docker_command(["docker", "image", "prune", "-a", "-f"])

        if success:
            typer.echo("✓ Removed all images")
        else:
            typer.echo(f"✗ Error removing images: {stderr}", err=True)

    # System prune
    if system_prune:
        typer.echo("\nRunning system prune...")
        success, stdout, stderr = run_docker_command(["docker", "system", "prune", "-f"])

        if success:
            typer.echo("✓ System prune completed")
        else:
            typer.echo(f"✗ Error during system prune: {stderr}", err=True)

    # Show disk usage after cleanup
    typer.echo("\n📊 Docker disk usage after cleanup:")
    success, stdout, stderr = run_docker_command(["docker", "system", "df"])

    if success:
        typer.echo(stdout)

    typer.echo(f"\n{'='*50}")
    typer.echo("Docker cleanup completed!")
    typer.echo(f"{'='*50}")


if __name__ == "__main__":
    app()
