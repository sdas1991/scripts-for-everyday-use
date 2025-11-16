#!/usr/bin/env python3
"""
Rebuild all Dockerfiles in a repository.
Ideal for microservice architectures with multiple services.
"""

import subprocess
from pathlib import Path
from typing import Optional, List
import typer

app = typer.Typer()


def find_dockerfiles(root_dir: Path, exclude_dirs: Optional[List[str]] = None) -> List[Path]:
    """
    Find all Dockerfiles in directory tree.

    Args:
        root_dir: Root directory to search
        exclude_dirs: Directory names to exclude (e.g., node_modules, .git)

    Returns:
        List of Dockerfile paths
    """
    if exclude_dirs is None:
        exclude_dirs = ["node_modules", ".git", "venv", "__pycache__", "dist", "build"]

    dockerfiles = []

    for path in root_dir.rglob("Dockerfile*"):
        # Check if any parent directory is in exclude list
        if any(excluded in path.parts for excluded in exclude_dirs):
            continue

        if path.is_file():
            dockerfiles.append(path)

    return sorted(dockerfiles)


def build_dockerfile(
    dockerfile: Path,
    tag_prefix: str = "",
    no_cache: bool = False,
    pull: bool = True
) -> tuple[bool, str]:
    """
    Build a Dockerfile.

    Args:
        dockerfile: Path to Dockerfile
        tag_prefix: Prefix for image tag
        no_cache: Build without cache
        pull: Pull base images

    Returns:
        Tuple of (success, message)
    """
    # Determine image tag from directory name
    service_name = dockerfile.parent.name
    tag = f"{tag_prefix}{service_name}:latest" if tag_prefix else f"{service_name}:latest"

    # Build command
    cmd = [
        "docker", "build",
        "-t", tag,
        "-f", str(dockerfile),
        str(dockerfile.parent)
    ]

    if no_cache:
        cmd.append("--no-cache")

    if pull:
        cmd.append("--pull")

    try:
        typer.echo(f"\n{'='*60}")
        typer.echo(f"Building: {service_name}")
        typer.echo(f"Dockerfile: {dockerfile}")
        typer.echo(f"Tag: {tag}")
        typer.echo(f"{'='*60}\n")

        result = subprocess.run(
            cmd,
            capture_output=False,  # Show build output in real-time
            text=True,
            timeout=600  # 10 minutes timeout
        )

        if result.returncode == 0:
            return True, f"✓ Successfully built {tag}"
        else:
            return False, f"✗ Failed to build {tag}"

    except subprocess.TimeoutExpired:
        return False, f"✗ Build timed out for {tag}"
    except Exception as e:
        return False, f"✗ Error building {tag}: {str(e)}"


@app.command()
def main(
    directory: Path = typer.Argument(
        Path.cwd(),
        help="Root directory to search for Dockerfiles"
    ),
    tag_prefix: str = typer.Option(
        "",
        "--prefix",
        "-p",
        help="Prefix for image tags (e.g., 'myapp-')"
    ),
    no_cache: bool = typer.Option(
        False,
        "--no-cache",
        help="Build without using cache"
    ),
    no_pull: bool = typer.Option(
        False,
        "--no-pull",
        help="Don't pull base images"
    ),
    pattern: Optional[str] = typer.Option(
        None,
        "--pattern",
        help="Only build Dockerfiles matching pattern (e.g., 'service-*')"
    ),
    parallel: bool = typer.Option(
        False,
        "--parallel",
        help="Build images in parallel (experimental)"
    )
):
    """
    Rebuild all Dockerfiles in a repository.

    Examples:
        # Build all Dockerfiles in current directory
        devscripts docker rebuild-all

        # Build with tag prefix
        devscripts docker rebuild-all --prefix myapp-

        # Build without cache
        devscripts docker rebuild-all --no-cache

        # Build only matching services
        devscripts docker rebuild-all --pattern "api-*"
    """
    if not directory.exists():
        typer.echo(f"Error: Directory '{directory}' not found", err=True)
        raise typer.Exit(1)

    # Find all Dockerfiles
    typer.echo(f"Searching for Dockerfiles in {directory}...\n")
    dockerfiles = find_dockerfiles(directory)

    if not dockerfiles:
        typer.echo("No Dockerfiles found", err=True)
        raise typer.Exit(1)

    # Filter by pattern if specified
    if pattern:
        import fnmatch
        dockerfiles = [
            df for df in dockerfiles
            if fnmatch.fnmatch(df.parent.name, pattern)
        ]

        if not dockerfiles:
            typer.echo(f"No Dockerfiles matching pattern '{pattern}'", err=True)
            raise typer.Exit(1)

    typer.echo(f"Found {len(dockerfiles)} Dockerfile(s):\n")
    for df in dockerfiles:
        typer.echo(f"  - {df.parent.name} ({df.relative_to(directory)})")

    typer.echo()

    # Build all Dockerfiles
    results = []

    if parallel:
        typer.echo("⚠️  Parallel building is experimental and may produce messy output\n")
        # TODO: Implement parallel building with proper output handling
        typer.echo("Parallel building not yet implemented. Building sequentially...\n")

    for dockerfile in dockerfiles:
        success, message = build_dockerfile(
            dockerfile,
            tag_prefix=tag_prefix,
            no_cache=no_cache,
            pull=not no_pull
        )
        results.append((dockerfile.parent.name, success, message))
        typer.echo(message)

    # Summary
    typer.echo(f"\n{'='*60}")
    typer.echo("Build Summary")
    typer.echo(f"{'='*60}\n")

    success_count = sum(1 for _, success, _ in results if success)
    fail_count = len(results) - success_count

    for service, success, message in results:
        status = "✓" if success else "✗"
        typer.echo(f"{status} {service}")

    typer.echo(f"\n{'='*60}")
    typer.echo(f"Total: {len(results)} | Success: {success_count} | Failed: {fail_count}")
    typer.echo(f"{'='*60}")

    if fail_count > 0:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
