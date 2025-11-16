#!/usr/bin/env python3
"""
Create and push a new feature branch with naming convention.
Enforces consistent branch naming across your team.
"""

import subprocess
import re
from pathlib import Path
from typing import Optional
from datetime import datetime
import typer

app = typer.Typer()


def run_git_command(cmd: list, cwd: Optional[Path] = None) -> tuple[bool, str, str]:
    """Run a Git command and return success status with output."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=30
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)


def sanitize_branch_name(name: str) -> str:
    """
    Sanitize branch name to comply with Git naming rules.

    - Convert to lowercase
    - Replace spaces and special chars with hyphens
    - Remove consecutive hyphens
    - Remove leading/trailing hyphens
    """
    # Convert to lowercase
    name = name.lower()

    # Replace spaces and special characters with hyphens
    name = re.sub(r'[^a-z0-9-_/]', '-', name)

    # Remove consecutive hyphens
    name = re.sub(r'-+', '-', name)

    # Remove leading/trailing hyphens
    name = name.strip('-')

    return name


@app.command()
def main(
    branch_name: str = typer.Argument(
        ...,
        help="Branch name or description"
    ),
    repo_path: Path = typer.Option(
        Path.cwd(),
        "--repo",
        "-r",
        help="Path to the repository"
    ),
    branch_type: str = typer.Option(
        "feature",
        "--type",
        "-t",
        help="Branch type: feature, bugfix, hotfix, release, etc."
    ),
    base_branch: str = typer.Option(
        "main",
        "--base",
        "-b",
        help="Base branch to create from"
    ),
    push: bool = typer.Option(
        True,
        "--push/--no-push",
        help="Push branch to remote after creation"
    ),
    prefix_user: bool = typer.Option(
        False,
        "--user-prefix",
        "-u",
        help="Add username prefix to branch name"
    ),
    prefix_date: bool = typer.Option(
        False,
        "--date-prefix",
        "-d",
        help="Add date prefix to branch name"
    )
):
    """
    Create and push a new branch with naming convention.

    Examples:
        # Create a feature branch
        devscripts git create-branch "add-user-authentication"

        # Create a bugfix branch
        devscripts git create-branch "fix-login-error" --type bugfix

        # Create branch with username prefix
        devscripts git create-branch "new-api" --user-prefix

        # Create from specific base branch without pushing
        devscripts git create-branch "experiment" --base develop --no-push
    """
    if not repo_path.exists():
        typer.echo(f"Error: Directory '{repo_path}' not found", err=True)
        raise typer.Exit(1)

    if not (repo_path / ".git").exists():
        typer.echo(f"Error: '{repo_path}' is not a Git repository", err=True)
        raise typer.Exit(1)

    # Build branch name with convention
    parts = []

    # Add type prefix
    if branch_type:
        parts.append(branch_type)

    # Add user prefix if requested
    if prefix_user:
        success, stdout, stderr = run_git_command(
            ["git", "config", "user.name"],
            repo_path
        )
        if success:
            username = stdout.strip().lower().replace(' ', '-')
            parts.append(username)

    # Add date prefix if requested
    if prefix_date:
        date_str = datetime.now().strftime("%Y%m%d")
        parts.append(date_str)

    # Add the actual branch name
    sanitized_name = sanitize_branch_name(branch_name)
    parts.append(sanitized_name)

    # Combine parts
    full_branch_name = '/'.join(parts) if '/' not in sanitized_name else sanitized_name

    typer.echo(f"Creating branch: {full_branch_name}\n")

    # Check if branch already exists
    success, stdout, stderr = run_git_command(
        ["git", "rev-parse", "--verify", full_branch_name],
        repo_path
    )

    if success:
        typer.echo(f"Error: Branch '{full_branch_name}' already exists", err=True)
        raise typer.Exit(1)

    # Fetch latest changes
    typer.echo("Fetching latest changes...")
    success, stdout, stderr = run_git_command(["git", "fetch", "origin"], repo_path)

    if not success:
        typer.echo(f"Warning: Could not fetch from origin: {stderr}", err=True)

    # Checkout base branch
    typer.echo(f"Checking out base branch: {base_branch}")
    success, stdout, stderr = run_git_command(
        ["git", "checkout", base_branch],
        repo_path
    )

    if not success:
        typer.echo(f"Error checking out {base_branch}: {stderr}", err=True)
        raise typer.Exit(1)

    # Pull latest changes from base branch
    typer.echo(f"Pulling latest changes from {base_branch}...")
    success, stdout, stderr = run_git_command(
        ["git", "pull", "origin", base_branch],
        repo_path
    )

    if not success:
        typer.echo(f"Warning: Could not pull from origin/{base_branch}: {stderr}", err=True)

    # Create new branch
    typer.echo(f"\nCreating new branch: {full_branch_name}")
    success, stdout, stderr = run_git_command(
        ["git", "checkout", "-b", full_branch_name],
        repo_path
    )

    if not success:
        typer.echo(f"Error creating branch: {stderr}", err=True)
        raise typer.Exit(1)

    typer.echo("✓ Branch created successfully")

    # Push to remote if requested
    if push:
        typer.echo(f"\nPushing branch to remote...")
        success, stdout, stderr = run_git_command(
            ["git", "push", "-u", "origin", full_branch_name],
            repo_path
        )

        if not success:
            typer.echo(f"Error pushing branch: {stderr}", err=True)
            typer.echo("Branch was created locally but not pushed to remote", err=True)
            raise typer.Exit(1)

        typer.echo("✓ Branch pushed to remote")

    typer.echo(f"\n{'='*50}")
    typer.echo(f"Branch '{full_branch_name}' is ready!")
    typer.echo(f"Base: {base_branch}")
    if push:
        typer.echo(f"Remote: origin/{full_branch_name}")
    typer.echo(f"{'='*50}")


if __name__ == "__main__":
    app()
