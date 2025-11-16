#!/usr/bin/env python3
"""
Show status of all Git repositories: current branch and uncommitted changes.
Provides a quick overview of your multi-repo workspace.
"""

import subprocess
from pathlib import Path
from typing import Optional, List
import typer

app = typer.Typer()


def is_git_repo(path: Path) -> bool:
    """Check if a directory is a Git repository."""
    return (path / ".git").exists()


def get_repo_status(repo_path: Path) -> dict:
    """
    Get status information for a repository.

    Args:
        repo_path: Path to the repository

    Returns:
        Dictionary with status information
    """
    status = {
        "path": repo_path,
        "branch": "unknown",
        "clean": True,
        "staged": 0,
        "modified": 0,
        "untracked": 0,
        "ahead": 0,
        "behind": 0
    }

    try:
        # Get current branch
        branch_result = subprocess.run(
            ["git", "-C", str(repo_path), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if branch_result.returncode == 0:
            status["branch"] = branch_result.stdout.strip()

        # Get status
        status_result = subprocess.run(
            ["git", "-C", str(repo_path), "status", "--porcelain", "-b"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if status_result.returncode == 0:
            lines = status_result.stdout.strip().split('\n')

            # Parse branch info (first line)
            if lines and lines[0].startswith('## '):
                branch_info = lines[0][3:]
                if '[ahead ' in branch_info:
                    status["ahead"] = int(branch_info.split('[ahead ')[1].split(']')[0].split(',')[0])
                if 'behind ' in branch_info:
                    status["behind"] = int(branch_info.split('behind ')[1].split(']')[0])

            # Parse file statuses
            for line in lines[1:]:
                if not line:
                    continue

                if line.startswith('??'):
                    status["untracked"] += 1
                    status["clean"] = False
                elif line[0] != ' ':  # Staged changes
                    status["staged"] += 1
                    status["clean"] = False
                elif line[1] != ' ':  # Modified but not staged
                    status["modified"] += 1
                    status["clean"] = False

    except Exception as e:
        typer.echo(f"Error getting status for {repo_path}: {e}", err=True)

    return status


@app.command()
def main(
    directory: Path = typer.Argument(
        Path.cwd(),
        help="Directory containing Git repositories"
    ),
    recursive: bool = typer.Option(
        False,
        "--recursive",
        "-r",
        help="Search recursively for all Git repos"
    ),
    show_clean: bool = typer.Option(
        True,
        "--show-clean/--hide-clean",
        help="Show repositories with no changes"
    )
):
    """
    Show status of all Git repositories.

    Examples:
        # Show status of all repos in current directory
        devscripts git status-all

        # Show status recursively
        devscripts git status-all ~/projects --recursive

        # Only show repos with changes
        devscripts git status-all --hide-clean
    """
    if not directory.exists():
        typer.echo(f"Error: Directory '{directory}' not found", err=True)
        raise typer.Exit(1)

    # Find all Git repositories
    repos = []

    if recursive:
        for git_dir in directory.rglob(".git"):
            if git_dir.is_dir():
                repos.append(git_dir.parent)
    else:
        if is_git_repo(directory):
            repos.append(directory)
        else:
            for subdir in directory.iterdir():
                if subdir.is_dir() and is_git_repo(subdir):
                    repos.append(subdir)

    if not repos:
        typer.echo(f"No Git repositories found in {directory}", err=True)
        raise typer.Exit(1)

    # Get status for all repositories
    statuses = []
    for repo in sorted(repos):
        status = get_repo_status(repo)
        statuses.append(status)

    # Display results
    typer.echo(f"\n{'='*80}")
    typer.echo(f"Git Repository Status Report - {len(repos)} repositories")
    typer.echo(f"{'='*80}\n")

    for status in statuses:
        # Skip clean repos if requested
        if not show_clean and status["clean"] and status["ahead"] == 0 and status["behind"] == 0:
            continue

        # Repository name
        repo_name = status["path"].name
        branch = status["branch"]

        # Status indicator
        if status["clean"] and status["ahead"] == 0 and status["behind"] == 0:
            indicator = "✓"
            color = typer.colors.GREEN
        else:
            indicator = "●"
            color = typer.colors.YELLOW

        typer.secho(f"{indicator} {repo_name}", fg=color, bold=True, nl=False)
        typer.echo(f" [{branch}]")

        # Details
        details = []
        if status["staged"] > 0:
            details.append(f"  Staged: {status['staged']}")
        if status["modified"] > 0:
            details.append(f"  Modified: {status['modified']}")
        if status["untracked"] > 0:
            details.append(f"  Untracked: {status['untracked']}")
        if status["ahead"] > 0:
            details.append(f"  Ahead: {status['ahead']}")
        if status["behind"] > 0:
            details.append(f"  Behind: {status['behind']}")

        if details:
            typer.echo('\n'.join(details))
        elif status["clean"]:
            typer.echo("  Clean working tree")

        typer.echo()  # Blank line between repos

    typer.echo(f"{'='*80}")


if __name__ == "__main__":
    app()
