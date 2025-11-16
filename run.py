#!/usr/bin/env python3
"""
DevScripts - Developer Automation CLI
Main entrypoint for all automation scripts.
"""

import typer
from devscripts import __version__

# Import all subcommands
from devscripts.git import clone_multiple, pull_all, status_all, sync_fork, create_branch
from devscripts.docker import cleanup, rebuild_all, follow_logs
from devscripts.kubernetes import restart_deployments, pod_logs, cleanup_pods
from devscripts.env import generate_ssh_key, bootstrap_dev, aws_sso_login
from devscripts.productivity import cleanup_projects, backup_configs, focus_timer, resource_monitor
from devscripts.ai import extract_errors, git_summary

# Create main app
app = typer.Typer(
    help="Developer automation scripts for everyday tasks",
    no_args_is_help=True,
    add_completion=False
)


def version_callback(value: bool):
    """Show version and exit."""
    if value:
        typer.echo(f"DevScripts v{__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        None,
        "--version",
        "-v",
        callback=version_callback,
        is_eager=True,
        help="Show version and exit"
    )
):
    """
    🚀 DevScripts - Developer Automation CLI

    A modular collection of automation scripts for everyday development tasks.

    Categories:
      • git          - Git repository automation
      • docker       - Docker container management
      • k8s          - Kubernetes utilities
      • env          - Environment setup
      • productivity - Productivity tools
      • ai           - AI-powered analysis tools
    """
    pass


# Git commands
git_app = typer.Typer(help="Git repository automation", no_args_is_help=True)
git_app.command("clone-multiple")(clone_multiple.main)
git_app.command("pull-all")(pull_all.main)
git_app.command("status-all")(status_all.main)
git_app.command("sync-fork")(sync_fork.main)
git_app.command("create-branch")(create_branch.main)
app.add_typer(git_app, name="git")

# Docker commands
docker_app = typer.Typer(help="Docker container management", no_args_is_help=True)
docker_app.command("cleanup")(cleanup.main)
docker_app.command("rebuild-all")(rebuild_all.main)
docker_app.command("follow-logs")(follow_logs.main)
app.add_typer(docker_app, name="docker")

# Kubernetes commands
k8s_app = typer.Typer(help="Kubernetes utilities", no_args_is_help=True)
k8s_app.command("restart-deployments")(restart_deployments.main)
k8s_app.command("pod-logs")(pod_logs.main)
k8s_app.command("cleanup-pods")(cleanup_pods.main)
app.add_typer(k8s_app, name="k8s")

# Environment commands
env_app = typer.Typer(help="Environment setup", no_args_is_help=True)
env_app.command("generate-ssh-key")(generate_ssh_key.main)
env_app.command("bootstrap-dev")(bootstrap_dev.main)
env_app.command("aws-sso-login")(aws_sso_login.main)
app.add_typer(env_app, name="env")

# Productivity commands
productivity_app = typer.Typer(help="Productivity tools", no_args_is_help=True)
productivity_app.command("cleanup-projects")(cleanup_projects.main)
productivity_app.command("backup-configs")(backup_configs.main)
productivity_app.command("focus-timer")(focus_timer.main)
productivity_app.command("resource-monitor")(resource_monitor.main)
app.add_typer(productivity_app, name="productivity")

# AI commands
ai_app = typer.Typer(help="AI-powered analysis tools", no_args_is_help=True)
ai_app.command("extract-errors")(extract_errors.main)
ai_app.command("git-summary")(git_summary.main)
app.add_typer(ai_app, name="ai")


if __name__ == "__main__":
    app()
