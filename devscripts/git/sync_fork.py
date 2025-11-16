#!/usr/bin/env python3
"""
Automatically sync a forked repository with upstream.
Keeps your fork up to date with the original repository.
"""

import subprocess
from pathlib import Path
from typing import Optional
import typer

app = typer.Typer()


def run_git_command(cmd: list, cwd: Optional[Path] = None) -> tuple[bool, str, str]:
    """
    Run a Git command and return success status with output.

    Returns:
        Tuple of (success, stdout, stderr)
    """
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=30
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"
    except Exception as e:
        return False, "", str(e)


@app.command()
def main(
    repo_path: Path = typer.Argument(
        Path.cwd(),
        help="Path to the forked repository"
    ),
    upstream_url: Optional[str] = typer.Option(
        None,
        "--upstream",
        "-u",
        help="Upstream repository URL (if not already configured)"
    ),
    branch: str = typer.Option(
        "main",
        "--branch",
        "-b",
        help="Branch to sync (default: main)"
    ),
    auto_push: bool = typer.Option(
        False,
        "--push",
        "-p",
        help="Automatically push changes to origin after syncing"
    )
):
    """
    Sync a forked repository with its upstream.

    Examples:
        # Sync current repository
        devscripts git sync-fork

        # Sync and push to origin
        devscripts git sync-fork --push

        # Sync specific branch with upstream URL
        devscripts git sync-fork --upstream git@github.com:original/repo.git --branch develop

        # Sync repository in different directory
        devscripts git sync-fork ~/projects/my-fork
    """
    if not repo_path.exists():
        typer.echo(f"Error: Directory '{repo_path}' not found", err=True)
        raise typer.Exit(1)

    if not (repo_path / ".git").exists():
        typer.echo(f"Error: '{repo_path}' is not a Git repository", err=True)
        raise typer.Exit(1)

    typer.echo(f"Syncing fork in: {repo_path}\n")

    # Check if upstream remote exists
    success, stdout, stderr = run_git_command(["git", "remote", "-v"], repo_path)

    if not success:
        typer.echo(f"Error checking remotes: {stderr}", err=True)
        raise typer.Exit(1)

    has_upstream = "upstream" in stdout

    # Add upstream remote if needed
    if not has_upstream:
        if not upstream_url:
            typer.echo("Error: No upstream remote configured and no --upstream URL provided", err=True)
            typer.echo("Add upstream with: --upstream <url>", err=True)
            raise typer.Exit(1)

        typer.echo(f"Adding upstream remote: {upstream_url}")
        success, stdout, stderr = run_git_command(
            ["git", "remote", "add", "upstream", upstream_url],
            repo_path
        )

        if not success:
            typer.echo(f"Error adding upstream: {stderr}", err=True)
            raise typer.Exit(1)
    else:
        # Show current upstream URL
        success, stdout, stderr = run_git_command(
            ["git", "remote", "get-url", "upstream"],
            repo_path
        )
        if success:
            typer.echo(f"Upstream: {stdout.strip()}")

    # Fetch from upstream
    typer.echo(f"\nFetching from upstream...")
    success, stdout, stderr = run_git_command(["git", "fetch", "upstream"], repo_path)

    if not success:
        typer.echo(f"Error fetching from upstream: {stderr}", err=True)
        raise typer.Exit(1)

    typer.echo("✓ Fetched from upstream")

    # Checkout the target branch
    typer.echo(f"\nChecking out {branch}...")
    success, stdout, stderr = run_git_command(["git", "checkout", branch], repo_path)

    if not success:
        typer.echo(f"Error checking out {branch}: {stderr}", err=True)
        raise typer.Exit(1)

    # Merge upstream changes
    typer.echo(f"Merging upstream/{branch}...")
    success, stdout, stderr = run_git_command(
        ["git", "merge", f"upstream/{branch}"],
        repo_path
    )

    if not success:
        typer.echo(f"Error merging upstream changes: {stderr}", err=True)
        typer.echo("\nYou may need to resolve conflicts manually", err=True)
        raise typer.Exit(1)

    if "Already up to date" in stdout:
        typer.echo("✓ Already up to date with upstream")
    else:
        typer.echo("✓ Successfully merged upstream changes")

    # Push to origin if requested
    if auto_push:
        typer.echo(f"\nPushing to origin/{branch}...")
        success, stdout, stderr = run_git_command(
            ["git", "push", "origin", branch],
            repo_path
        )

        if not success:
            typer.echo(f"Error pushing to origin: {stderr}", err=True)
            raise typer.Exit(1)

        typer.echo("✓ Pushed to origin")

    typer.echo(f"\n{'='*50}")
    typer.echo("Fork sync completed successfully!")
    if not auto_push:
        typer.echo(f"Run 'git push origin {branch}' to push changes to your fork")
    typer.echo(f"{'='*50}")


if __name__ == "__main__":
    app()
