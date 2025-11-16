#!/usr/bin/env python3
"""
Pull latest changes in all Git repositories within a directory.
Ideal for monorepos or multi-service projects.
"""

import subprocess
from pathlib import Path
from typing import Optional
import typer

app = typer.Typer()


def is_git_repo(path: Path) -> bool:
    """Check if a directory is a Git repository."""
    return (path / ".git").exists()


def pull_repo(repo_path: Path) -> dict:
    """
    Pull latest changes for a repository.

    Args:
        repo_path: Path to the repository

    Returns:
        Dictionary with status information
    """
    result = {
        "path": repo_path,
        "success": False,
        "message": "",
        "branch": ""
    }

    try:
        # Get current branch
        branch_result = subprocess.run(
            ["git", "-C", str(repo_path), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5
        )
        result["branch"] = branch_result.stdout.strip() if branch_result.returncode == 0 else "unknown"

        # Pull latest changes
        pull_result = subprocess.run(
            ["git", "-C", str(repo_path), "pull"],
            capture_output=True,
            text=True,
            timeout=30
        )

        if pull_result.returncode == 0:
            result["success"] = True
            # Check if already up to date or had updates
            if "Already up to date" in pull_result.stdout:
                result["message"] = "Already up to date"
            else:
                result["message"] = "Updated successfully"
        else:
            result["message"] = pull_result.stderr.strip() or "Pull failed"

    except subprocess.TimeoutExpired:
        result["message"] = "Timeout"
    except Exception as e:
        result["message"] = str(e)

    return result


@app.command()
def main(
    directory: Path = typer.Argument(
        Path.cwd(),
        help="Directory containing Git repositories"
    ),
    depth: int = typer.Option(
        1,
        "--depth",
        "-d",
        help="How many levels deep to search for Git repos (1 = immediate subdirectories)"
    ),
    recursive: bool = typer.Option(
        False,
        "--recursive",
        "-r",
        help="Search recursively for all Git repos (ignores depth)"
    )
):
    """
    Pull latest changes in all Git repositories.

    Examples:
        # Pull all repos in current directory
        devscripts git pull-all

        # Pull all repos in specific directory
        devscripts git pull-all ~/projects

        # Search recursively for all Git repos
        devscripts git pull-all ~/projects --recursive
    """
    if not directory.exists():
        typer.echo(f"Error: Directory '{directory}' not found", err=True)
        raise typer.Exit(1)

    # Find all Git repositories
    repos = []

    if recursive:
        # Recursively find all .git directories
        for git_dir in directory.rglob(".git"):
            if git_dir.is_dir():
                repos.append(git_dir.parent)
    else:
        # Search at specified depth
        if depth == 0 and is_git_repo(directory):
            repos.append(directory)
        else:
            # Search subdirectories
            for subdir in directory.iterdir():
                if subdir.is_dir() and is_git_repo(subdir):
                    repos.append(subdir)

    if not repos:
        typer.echo(f"No Git repositories found in {directory}", err=True)
        raise typer.Exit(1)

    typer.echo(f"Found {len(repos)} Git repositories\n")

    # Pull all repositories
    results = []
    for repo in sorted(repos):
        typer.echo(f"Processing: {repo.name}...", nl=False)
        result = pull_repo(repo)
        results.append(result)

        # Print result
        status = "✓" if result["success"] else "✗"
        typer.echo(f" {status} [{result['branch']}] {result['message']}")

    # Summary
    success_count = sum(1 for r in results if r["success"])
    fail_count = len(results) - success_count

    typer.echo(f"\n{'='*50}")
    typer.echo(f"Summary: {success_count} successful, {fail_count} failed")
    typer.echo(f"{'='*50}")

    if fail_count > 0:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
