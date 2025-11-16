#!/usr/bin/env python3
"""
Summarize Git commits in natural language.
Get a quick overview of what changed in your repository.
"""

import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from collections import Counter
from typing import Optional, List
import typer

app = typer.Typer()


def run_git_command(cmd: List[str], cwd: Path) -> tuple[bool, str, str]:
    """Run git command and return result."""
    try:
        result = subprocess.run(
            ["git"] + cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)


def parse_commits(git_log: str) -> List[dict]:
    """Parse git log output into structured commits."""
    commits = []

    for line in git_log.strip().split('\n'):
        if not line:
            continue

        # Format: hash|author|date|message
        parts = line.split('|', 3)
        if len(parts) == 4:
            commits.append({
                'hash': parts[0],
                'author': parts[1],
                'date': parts[2],
                'message': parts[3]
            })

    return commits


def categorize_commits(commits: List[dict]) -> dict:
    """Categorize commits by type."""
    categories = {
        'features': [],
        'fixes': [],
        'docs': [],
        'refactor': [],
        'tests': [],
        'chore': [],
        'other': []
    }

    for commit in commits:
        message = commit['message'].lower()

        if any(word in message for word in ['feat', 'feature', 'add', 'implement']):
            categories['features'].append(commit)
        elif any(word in message for word in ['fix', 'bug', 'patch', 'resolve']):
            categories['fixes'].append(commit)
        elif any(word in message for word in ['doc', 'readme', 'comment']):
            categories['docs'].append(commit)
        elif any(word in message for word in ['refactor', 'restructure', 'reorganize']):
            categories['refactor'].append(commit)
        elif any(word in message for word in ['test', 'spec']):
            categories['tests'].append(commit)
        elif any(word in message for word in ['chore', 'build', 'ci', 'config']):
            categories['chore'].append(commit)
        else:
            categories['other'].append(commit)

    return categories


def generate_summary(commits: List[dict], categories: dict, repo_path: Path) -> str:
    """Generate human-readable summary."""
    lines = []

    lines.append("="*80)
    lines.append(f"GIT COMMIT SUMMARY - {repo_path.name}")
    lines.append("="*80)
    lines.append("")

    # Overall statistics
    lines.append(f"Total commits: {len(commits)}")

    if commits:
        # Date range
        first_date = commits[-1]['date']
        last_date = commits[0]['date']
        lines.append(f"Date range: {first_date} to {last_date}")

        # Contributors
        authors = Counter(commit['author'] for commit in commits)
        lines.append(f"Contributors: {len(authors)}")

        lines.append("")
        lines.append("Top Contributors:")
        for author, count in authors.most_common(5):
            lines.append(f"  {author:<30} {count:>3} commits")

    lines.append("")
    lines.append("="*80)
    lines.append("CHANGES BY CATEGORY")
    lines.append("="*80)
    lines.append("")

    # Features
    if categories['features']:
        lines.append(f"✨ Features ({len(categories['features'])} commits)")
        lines.append("-" * 80)
        for commit in categories['features'][:10]:
            lines.append(f"  • {commit['message']} ({commit['hash'][:7]})")
        if len(categories['features']) > 10:
            lines.append(f"  ... and {len(categories['features']) - 10} more")
        lines.append("")

    # Bug fixes
    if categories['fixes']:
        lines.append(f"🐛 Bug Fixes ({len(categories['fixes'])} commits)")
        lines.append("-" * 80)
        for commit in categories['fixes'][:10]:
            lines.append(f"  • {commit['message']} ({commit['hash'][:7]})")
        if len(categories['fixes']) > 10:
            lines.append(f"  ... and {len(categories['fixes']) - 10} more")
        lines.append("")

    # Documentation
    if categories['docs']:
        lines.append(f"📚 Documentation ({len(categories['docs'])} commits)")
        lines.append("-" * 80)
        for commit in categories['docs'][:5]:
            lines.append(f"  • {commit['message']} ({commit['hash'][:7]})")
        if len(categories['docs']) > 5:
            lines.append(f"  ... and {len(categories['docs']) - 5} more")
        lines.append("")

    # Refactoring
    if categories['refactor']:
        lines.append(f"♻️  Refactoring ({len(categories['refactor'])} commits)")
        lines.append("-" * 80)
        for commit in categories['refactor'][:5]:
            lines.append(f"  • {commit['message']} ({commit['hash'][:7]})")
        if len(categories['refactor']) > 5:
            lines.append(f"  ... and {len(categories['refactor']) - 5} more")
        lines.append("")

    # Tests
    if categories['tests']:
        lines.append(f"🧪 Tests ({len(categories['tests'])} commits)")
        lines.append("-" * 80)
        for commit in categories['tests'][:5]:
            lines.append(f"  • {commit['message']} ({commit['hash'][:7]})")
        if len(categories['tests']) > 5:
            lines.append(f"  ... and {len(categories['tests']) - 5} more")
        lines.append("")

    # Other
    if categories['other']:
        lines.append(f"📦 Other Changes ({len(categories['other'])} commits)")
        lines.append("-" * 80)
        for commit in categories['other'][:5]:
            lines.append(f"  • {commit['message']} ({commit['hash'][:7]})")
        if len(categories['other']) > 5:
            lines.append(f"  ... and {len(categories['other']) - 5} more")
        lines.append("")

    lines.append("="*80)

    return '\n'.join(lines)


@app.command()
def main(
    repo_path: Path = typer.Argument(
        Path.cwd(),
        help="Path to Git repository"
    ),
    since: Optional[str] = typer.Option(
        "7d",
        "--since",
        "-s",
        help="Show commits since (e.g., '7d', '1w', '1m', '2023-01-01')"
    ),
    author: Optional[str] = typer.Option(
        None,
        "--author",
        "-a",
        help="Filter by author"
    ),
    branch: Optional[str] = typer.Option(
        None,
        "--branch",
        "-b",
        help="Branch to analyze (default: current branch)"
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file for summary"
    )
):
    """
    Summarize Git commits in natural language.

    Examples:
        # Summarize last 7 days
        devscripts ai git-summary

        # Summarize last 30 days
        devscripts ai git-summary --since 30d

        # Summarize specific author's commits
        devscripts ai git-summary --author "John Doe"

        # Summarize specific branch
        devscripts ai git-summary --branch develop --since 14d

        # Save summary to file
        devscripts ai git-summary --output summary.txt
    """
    if not repo_path.exists():
        typer.echo(f"Error: Directory '{repo_path}' not found", err=True)
        raise typer.Exit(1)

    if not (repo_path / ".git").exists():
        typer.echo(f"Error: '{repo_path}' is not a Git repository", err=True)
        raise typer.Exit(1)

    typer.echo(f"\n📊 Analyzing Git history for: {repo_path.name}\n")

    # Build git log command
    cmd = [
        "log",
        "--pretty=format:%H|%an|%ai|%s",
        f"--since={since}"
    ]

    if author:
        cmd.append(f"--author={author}")

    if branch:
        cmd.append(branch)

    # Get commit history
    typer.echo("Fetching commit history...")
    success, stdout, stderr = run_git_command(cmd, repo_path)

    if not success:
        typer.echo(f"Error getting Git log: {stderr}", err=True)
        raise typer.Exit(1)

    if not stdout.strip():
        typer.echo("No commits found in the specified range", err=True)
        raise typer.Exit(0)

    # Parse commits
    commits = parse_commits(stdout)

    typer.echo(f"Found {len(commits)} commits")
    typer.echo("Categorizing commits...")

    # Categorize commits
    categories = categorize_commits(commits)

    # Generate summary
    summary = generate_summary(commits, categories, repo_path)

    # Output
    if output:
        try:
            with open(output, 'w') as f:
                f.write(summary)

            typer.echo(f"\n✓ Summary written to: {output}\n")

        except Exception as e:
            typer.echo(f"Error writing output file: {e}", err=True)
            raise typer.Exit(1)

    typer.echo("\n" + summary + "\n")


if __name__ == "__main__":
    app()
