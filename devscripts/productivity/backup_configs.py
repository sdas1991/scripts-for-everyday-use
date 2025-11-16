#!/usr/bin/env python3
"""
Auto-backup dotfiles and configs to a tarball or Git repo.
Never lose your configuration files again.
"""

import subprocess
import tarfile
from pathlib import Path
from datetime import datetime
from typing import List, Optional
import typer

app = typer.Typer()


DEFAULT_FILES = [
    ".bashrc",
    ".zshrc",
    ".vimrc",
    ".gitconfig",
    ".tmux.conf",
    ".profile",
    ".bash_profile"
]

DEFAULT_DIRS = [
    ".ssh",
    ".aws",
    ".config",
    ".vim",
    ".oh-my-zsh"
]


@app.command()
def main(
    output_dir: Path = typer.Option(
        Path.home() / "backups",
        "--output",
        "-o",
        help="Output directory for backups"
    ),
    backup_type: str = typer.Option(
        "tarball",
        "--type",
        "-t",
        help="Backup type: tarball or git"
    ),
    git_repo: Optional[Path] = typer.Option(
        None,
        "--git-repo",
        "-g",
        help="Git repository path (for git backup type)"
    ),
    include_files: Optional[List[str]] = typer.Option(
        None,
        "--include",
        "-i",
        help="Additional files to include"
    ),
    exclude_sensitive: bool = typer.Option(
        True,
        "--exclude-sensitive/--include-sensitive",
        help="Exclude sensitive files like SSH private keys"
    )
):
    """
    Backup dotfiles and configuration files.

    Examples:
        # Create tarball backup
        devscripts productivity backup-configs

        # Backup to Git repository
        devscripts productivity backup-configs --type git --git-repo ~/dotfiles

        # Include additional files
        devscripts productivity backup-configs --include .custom_config
    """
    typer.echo("\n💾 Starting configuration backup\n")

    home = Path.home()

    # Build list of files to backup
    files_to_backup = []

    # Add default files
    for file_name in DEFAULT_FILES:
        file_path = home / file_name
        if file_path.exists():
            files_to_backup.append(file_path)

    # Add default directories (excluding sensitive files if requested)
    for dir_name in DEFAULT_DIRS:
        dir_path = home / dir_name

        if not dir_path.exists():
            continue

        # For sensitive directories, be selective
        if exclude_sensitive and dir_name in [".ssh", ".aws"]:
            # Only backup config files, not keys
            if dir_name == ".ssh":
                for config_file in ["config", "known_hosts"]:
                    config_path = dir_path / config_file
                    if config_path.exists():
                        files_to_backup.append(config_path)
            elif dir_name == ".aws":
                for config_file in ["config"]:  # Exclude credentials
                    config_path = dir_path / config_file
                    if config_path.exists():
                        files_to_backup.append(config_path)
        else:
            files_to_backup.append(dir_path)

    # Add additional files
    if include_files:
        for file_name in include_files:
            file_path = home / file_name
            if file_path.exists():
                files_to_backup.append(file_path)

    if not files_to_backup:
        typer.echo("No configuration files found to backup", err=True)
        raise typer.Exit(1)

    typer.echo(f"Found {len(files_to_backup)} files/directories to backup:\n")
    for path in files_to_backup:
        typer.echo(f"  - {path.relative_to(home)}")

    typer.echo()

    # Perform backup based on type
    if backup_type == "tarball":
        # Create output directory
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = output_dir / f"configs_backup_{timestamp}.tar.gz"

        typer.echo(f"Creating tarball: {backup_file}\n")

        # Create tarball
        try:
            with tarfile.open(backup_file, "w:gz") as tar:
                for path in files_to_backup:
                    arcname = path.relative_to(home)
                    tar.add(path, arcname=arcname)
                    typer.echo(f"✓ Added {arcname}")

            typer.echo(f"\n{'='*60}")
            typer.echo(f"Backup created successfully!")
            typer.echo(f"Location: {backup_file}")
            typer.echo(f"Size: {backup_file.stat().st_size / 1024 / 1024:.2f} MB")
            typer.echo(f"{'='*60}\n")

        except Exception as e:
            typer.echo(f"Error creating backup: {e}", err=True)
            raise typer.Exit(1)

    elif backup_type == "git":
        if not git_repo:
            typer.echo("Error: --git-repo required for git backup type", err=True)
            raise typer.Exit(1)

        git_repo = git_repo.expanduser()

        # Create or verify git repo
        if not git_repo.exists():
            typer.echo(f"Creating Git repository: {git_repo}\n")
            git_repo.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "init"], cwd=git_repo)

        if not (git_repo / ".git").exists():
            typer.echo(f"Error: {git_repo} is not a Git repository", err=True)
            raise typer.Exit(1)

        typer.echo(f"Copying files to Git repository...\n")

        # Copy files to git repo
        import shutil

        for path in files_to_backup:
            rel_path = path.relative_to(home)
            dest = git_repo / rel_path

            try:
                if path.is_dir():
                    if dest.exists():
                        shutil.rmtree(dest)
                    shutil.copytree(path, dest, symlinks=True)
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, dest)

                typer.echo(f"✓ Copied {rel_path}")

            except Exception as e:
                typer.echo(f"✗ Failed to copy {rel_path}: {e}", err=True)

        # Git commit
        typer.echo(f"\nCommitting changes to Git...\n")

        subprocess.run(["git", "add", "."], cwd=git_repo)

        commit_msg = f"Backup configs - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        result = subprocess.run(
            ["git", "commit", "-m", commit_msg],
            cwd=git_repo,
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            typer.echo("✓ Changes committed to Git")

            # Show git log
            log_result = subprocess.run(
                ["git", "log", "--oneline", "-5"],
                cwd=git_repo,
                capture_output=True,
                text=True
            )

            if log_result.returncode == 0:
                typer.echo(f"\nRecent commits:")
                typer.echo(log_result.stdout)

            typer.echo(f"{'='*60}")
            typer.echo("Backup completed successfully!")
            typer.echo(f"Repository: {git_repo}")
            typer.echo(f"{'='*60}\n")

            typer.echo("📌 To push to remote:")
            typer.echo(f"  cd {git_repo}")
            typer.echo("  git remote add origin <remote-url>")
            typer.echo("  git push -u origin main")
            typer.echo()

        elif "nothing to commit" in result.stdout:
            typer.echo("ℹ️  No changes to commit (already up to date)")
        else:
            typer.echo(f"Error committing changes: {result.stderr}", err=True)
            raise typer.Exit(1)

    else:
        typer.echo(f"Error: Unknown backup type '{backup_type}'", err=True)
        typer.echo("Supported types: tarball, git", err=True)
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
