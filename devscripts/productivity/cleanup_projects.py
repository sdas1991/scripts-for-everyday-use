#!/usr/bin/env python3
"""
Clean up node_modules, build folders, and caches.
Reclaim disk space by removing temporary development files.
"""

import subprocess
from pathlib import Path
from typing import List, Optional
import typer

app = typer.Typer()


def get_directory_size(path: Path) -> int:
    """Get total size of directory in bytes."""
    total = 0
    try:
        for item in path.rglob('*'):
            if item.is_file():
                total += item.stat().st_size
    except:
        pass
    return total


def format_size(bytes: int) -> str:
    """Format bytes to human-readable size."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes < 1024.0:
            return f"{bytes:.2f} {unit}"
        bytes /= 1024.0
    return f"{bytes:.2f} TB"


def find_directories(root: Path, names: List[str], exclude_dirs: Optional[List[str]] = None) -> List[Path]:
    """
    Find directories by name.

    Args:
        root: Root directory to search
        names: Directory names to find
        exclude_dirs: Directory names to skip

    Returns:
        List of found directory paths
    """
    if exclude_dirs is None:
        exclude_dirs = [".git", ".svn"]

    found = []

    for name in names:
        for path in root.rglob(name):
            # Skip if in excluded directory
            if any(excluded in path.parts for excluded in exclude_dirs):
                continue

            if path.is_dir():
                found.append(path)

    return found


@app.command()
def main(
    directory: Path = typer.Argument(
        Path.cwd(),
        help="Root directory to search for cleanable directories"
    ),
    node_modules: bool = typer.Option(
        True,
        "--node-modules/--no-node-modules",
        help="Remove node_modules directories"
    ),
    build_dirs: bool = typer.Option(
        True,
        "--build/--no-build",
        help="Remove build/dist directories"
    ),
    python_cache: bool = typer.Option(
        True,
        "--python-cache/--no-python-cache",
        help="Remove Python cache (__pycache__, *.pyc)"
    ),
    coverage: bool = typer.Option(
        True,
        "--coverage/--no-coverage",
        help="Remove coverage reports"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be deleted without actually deleting"
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Skip confirmation prompt"
    )
):
    """
    Clean up development directories to reclaim disk space.

    Examples:
        # Clean up current directory
        devscripts productivity cleanup-projects

        # Dry run to see what would be deleted
        devscripts productivity cleanup-projects --dry-run

        # Only clean node_modules
        devscripts productivity cleanup-projects --no-build --no-python-cache --no-coverage

        # Clean specific directory
        devscripts productivity cleanup-projects ~/projects
    """
    if not directory.exists():
        typer.echo(f"Error: Directory '{directory}' not found", err=True)
        raise typer.Exit(1)

    typer.echo(f"\n🔍 Searching for cleanable directories in: {directory}\n")

    # Find directories to clean
    to_clean = []

    if node_modules:
        typer.echo("Searching for node_modules...")
        dirs = find_directories(directory, ["node_modules"])
        to_clean.extend([("node_modules", d) for d in dirs])

    if build_dirs:
        typer.echo("Searching for build/dist directories...")
        dirs = find_directories(directory, ["build", "dist", "out", ".next", "target"])
        to_clean.extend([("build", d) for d in dirs])

    if python_cache:
        typer.echo("Searching for Python cache...")
        dirs = find_directories(directory, ["__pycache__", ".pytest_cache", ".mypy_cache"])
        to_clean.extend([("python_cache", d) for d in dirs])

    if coverage:
        typer.echo("Searching for coverage reports...")
        dirs = find_directories(directory, [".coverage", "htmlcov", "coverage"])
        to_clean.extend([("coverage", d) for d in dirs])

    if not to_clean:
        typer.echo("\n✓ No directories found to clean")
        return

    # Calculate sizes
    typer.echo(f"\n📊 Calculating sizes...\n")

    total_size = 0
    items_by_type = {}

    for dir_type, path in to_clean:
        size = get_directory_size(path)
        total_size += size

        if dir_type not in items_by_type:
            items_by_type[dir_type] = []

        items_by_type[dir_type].append((path, size))

    # Display summary
    typer.echo(f"{'='*70}")
    typer.echo(f"Found {len(to_clean)} directories totaling {format_size(total_size)}")
    typer.echo(f"{'='*70}\n")

    for dir_type, items in items_by_type.items():
        type_size = sum(size for _, size in items)
        typer.echo(f"{dir_type}: {len(items)} directories, {format_size(type_size)}")

        if len(items) <= 10:
            for path, size in items:
                rel_path = path.relative_to(directory) if path.is_relative_to(directory) else path
                typer.echo(f"  - {rel_path} ({format_size(size)})")
        else:
            typer.echo(f"  (showing first 10 of {len(items)})")
            for path, size in items[:10]:
                rel_path = path.relative_to(directory) if path.is_relative_to(directory) else path
                typer.echo(f"  - {rel_path} ({format_size(size)})")

        typer.echo()

    if dry_run:
        typer.echo(f"{'='*70}")
        typer.echo("DRY RUN - No directories were deleted")
        typer.echo(f"Would reclaim: {format_size(total_size)}")
        typer.echo(f"{'='*70}")
        return

    # Confirm deletion
    if not force:
        typer.echo(f"{'='*70}")
        confirm = typer.confirm(f"Delete these directories and reclaim {format_size(total_size)}?")
        if not confirm:
            typer.echo("Cleanup cancelled")
            raise typer.Exit(0)

    # Delete directories
    typer.echo(f"\n🗑️  Deleting directories...\n")

    deleted_count = 0
    failed_count = 0
    reclaimed = 0

    for dir_type, path in to_clean:
        size = get_directory_size(path)

        try:
            import shutil
            shutil.rmtree(path)
            deleted_count += 1
            reclaimed += size
            typer.echo(f"✓ Deleted {path.name} ({format_size(size)})")
        except Exception as e:
            failed_count += 1
            typer.echo(f"✗ Failed to delete {path}: {e}", err=True)

    # Summary
    typer.echo(f"\n{'='*70}")
    typer.echo("Cleanup Summary")
    typer.echo(f"{'='*70}")
    typer.echo(f"Deleted: {deleted_count} directories")
    typer.echo(f"Failed: {failed_count} directories")
    typer.echo(f"Space reclaimed: {format_size(reclaimed)}")
    typer.echo(f"{'='*70}\n")

    if failed_count > 0:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
