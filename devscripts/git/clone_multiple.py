#!/usr/bin/env python3
"""
Clone multiple repositories from a list or file.
Useful for setting up multi-repo projects or monorepos.
"""

import subprocess
import sys
from pathlib import Path
from typing import List, Optional
import typer

app = typer.Typer()


def clone_repo(repo_url: str, target_dir: Optional[Path] = None) -> bool:
    """
    Clone a single repository.

    Args:
        repo_url: Git repository URL
        target_dir: Optional target directory

    Returns:
        True if successful, False otherwise
    """
    try:
        cmd = ["git", "clone", repo_url]
        if target_dir:
            cmd.append(str(target_dir))

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            typer.echo(f"✓ Successfully cloned: {repo_url}", err=False)
            return True
        else:
            typer.echo(f"✗ Failed to clone {repo_url}: {result.stderr}", err=True)
            return False
    except Exception as e:
        typer.echo(f"✗ Error cloning {repo_url}: {str(e)}", err=True)
        return False


@app.command()
def main(
    repos_file: Optional[Path] = typer.Option(
        None,
        "--file",
        "-f",
        help="File containing repository URLs (one per line)"
    ),
    repos: Optional[List[str]] = typer.Argument(
        None,
        help="Repository URLs to clone"
    ),
    base_dir: Optional[Path] = typer.Option(
        None,
        "--dir",
        "-d",
        help="Base directory to clone repos into"
    )
):
    """
    Clone multiple Git repositories at once.

    Examples:
        # Clone from command line arguments
        devscripts git clone-multiple git@github.com:org/repo1.git git@github.com:org/repo2.git

        # Clone from a file
        devscripts git clone-multiple --file repos.txt

        # Clone into specific directory
        devscripts git clone-multiple --dir ~/projects --file repos.txt
    """
    repo_list: List[str] = []

    # Load repos from file if specified
    if repos_file:
        if not repos_file.exists():
            typer.echo(f"Error: File '{repos_file}' not found", err=True)
            raise typer.Exit(1)

        with open(repos_file, 'r') as f:
            repo_list.extend([line.strip() for line in f if line.strip() and not line.startswith('#')])

    # Add repos from command line arguments
    if repos:
        repo_list.extend(repos)

    if not repo_list:
        typer.echo("Error: No repositories specified", err=True)
        typer.echo("Use --file to specify a file or provide repo URLs as arguments", err=True)
        raise typer.Exit(1)

    # Change to base directory if specified
    original_dir = Path.cwd()
    if base_dir:
        base_dir.mkdir(parents=True, exist_ok=True)
        import os
        os.chdir(base_dir)
        typer.echo(f"Cloning into: {base_dir.absolute()}\n")

    # Clone all repositories
    success_count = 0
    fail_count = 0

    typer.echo(f"Cloning {len(repo_list)} repositories...\n")

    for repo_url in repo_list:
        if clone_repo(repo_url):
            success_count += 1
        else:
            fail_count += 1

    # Restore original directory
    import os
    os.chdir(original_dir)

    # Summary
    typer.echo(f"\n{'='*50}")
    typer.echo(f"Summary: {success_count} successful, {fail_count} failed")
    typer.echo(f"{'='*50}")

    if fail_count > 0:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
