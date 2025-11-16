#!/usr/bin/env python3
"""
Changelog Generator - Automatically generate CHANGELOG.md from Git commits.

This utility helps you:
- Generate professional changelogs from Git history
- Follow Keep a Changelog format (https://keepachangelog.com)
- Categorize changes (Added, Changed, Fixed, etc.)
- Create release notes automatically
- Maintain version history

HOW IT WORKS:
1. Analyzes Git commit messages since last tag/version
2. Categorizes commits based on conventional commit format or keywords
3. Groups changes by type (features, fixes, breaking changes, etc.)
4. Formats output according to Keep a Changelog standard
5. Can update existing CHANGELOG.md or create new one

COMMIT MESSAGE CONVENTIONS:
The tool recognizes these patterns:
- feat/feature: New features → "Added" section
- fix/bug: Bug fixes → "Fixed" section
- docs: Documentation → "Documentation" section
- refactor: Code refactoring → "Changed" section
- perf: Performance improvements → "Changed" section
- test: Tests → "Changed" section
- breaking/!: Breaking changes → "Breaking Changes" section

EXAMPLES:
  feat: Add user authentication
  fix: Resolve login timeout issue
  docs: Update API documentation
  refactor: Improve error handling
  perf: Optimize database queries
  breaking: Remove deprecated API endpoints

OUTPUT FORMAT (Keep a Changelog):
```markdown
# Changelog

## [1.2.0] - 2025-01-16

### Added
- User authentication with OAuth2
- Dark mode support

### Fixed
- Login timeout issue
- Profile update bug

### Changed
- Improved error handling
- Optimized database queries
```
"""

import subprocess
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
import typer

app = typer.Typer()


def run_git_command(cmd: List[str], cwd: Path) -> Tuple[bool, str, str]:
    """
    Execute a Git command.

    Args:
        cmd: Git command and arguments
        cwd: Working directory

    Returns:
        Tuple of (success, stdout, stderr)
    """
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


def get_latest_tag(repo_path: Path) -> Optional[str]:
    """
    Get the most recent Git tag.

    Args:
        repo_path: Path to Git repository

    Returns:
        Tag name or None if no tags exist
    """
    success, stdout, stderr = run_git_command(
        ["describe", "--tags", "--abbrev=0"],
        repo_path
    )

    if success and stdout.strip():
        return stdout.strip()

    return None


def get_commits_since(repo_path: Path, since: Optional[str] = None) -> List[Dict[str, str]]:
    """
    Get Git commits since a specific reference (tag, commit, date).

    Args:
        repo_path: Path to Git repository
        since: Git reference to start from (tag, commit hash, or date)

    Returns:
        List of commit dictionaries
    """
    # Build git log command
    # Format: hash|author|date|subject|body
    cmd = ["log", "--pretty=format:%H|%an|%ai|%s|%b", "--no-merges"]

    if since:
        cmd.append(f"{since}..HEAD")

    success, stdout, stderr = run_git_command(cmd, repo_path)

    if not success:
        return []

    commits = []

    # Parse commits (separated by blank lines)
    current_commit = None

    for line in stdout.split('\n'):
        if '|' in line and line.count('|') >= 4:
            # New commit header
            if current_commit:
                commits.append(current_commit)

            parts = line.split('|', 4)
            current_commit = {
                'hash': parts[0],
                'author': parts[1],
                'date': parts[2],
                'subject': parts[3],
                'body': parts[4] if len(parts) > 4 else ''
            }
        elif current_commit and line.strip():
            # Continuation of commit body
            current_commit['body'] += '\n' + line

    # Add last commit
    if current_commit:
        commits.append(current_commit)

    return commits


def categorize_commit(commit: Dict[str, str]) -> str:
    """
    Categorize a commit based on its message.

    Categories follow Keep a Changelog format:
    - Added: New features
    - Changed: Changes in existing functionality
    - Deprecated: Soon-to-be removed features
    - Removed: Removed features
    - Fixed: Bug fixes
    - Security: Security fixes

    Args:
        commit: Commit dictionary with subject and body

    Returns:
        Category name
    """
    subject = commit['subject'].lower()
    body = commit['body'].lower()
    full_message = f"{subject} {body}"

    # Check for breaking changes first
    if 'breaking' in full_message or '!' in subject[:20]:
        return 'Breaking Changes'

    # Security fixes
    if any(word in full_message for word in ['security', 'vulnerability', 'cve']):
        return 'Security'

    # New features
    if any(word in subject for word in ['feat', 'feature', 'add', 'implement', 'introduce']):
        return 'Added'

    # Bug fixes
    if any(word in subject for word in ['fix', 'bug', 'resolve', 'patch']):
        return 'Fixed'

    # Removals
    if any(word in subject for word in ['remove', 'delete', 'drop']):
        return 'Removed'

    # Deprecations
    if 'deprecate' in subject:
        return 'Deprecated'

    # Documentation
    if any(word in subject for word in ['doc', 'docs', 'readme']):
        return 'Documentation'

    # Everything else is a change
    return 'Changed'


def format_changelog_entry(commit: Dict[str, str]) -> str:
    """
    Format a commit as a changelog entry.

    Args:
        commit: Commit dictionary

    Returns:
        Formatted changelog line
    """
    # Clean up commit subject
    subject = commit['subject']

    # Remove conventional commit prefix (feat:, fix:, etc.)
    subject = re.sub(r'^(feat|feature|fix|bug|docs?|refactor|perf|test|chore|breaking):\s*', '', subject, flags=re.IGNORECASE)

    # Capitalize first letter
    subject = subject[0].upper() + subject[1:] if subject else subject

    # Add period if not present
    if subject and not subject.endswith(('.', '!', '?')):
        subject += ''

    # Format with commit hash
    hash_short = commit['hash'][:7]

    return f"- {subject} ([{hash_short}](commit/{hash_short}))"


def generate_changelog(
    commits: List[Dict[str, str]],
    version: str,
    date: str
) -> str:
    """
    Generate changelog content from commits.

    Args:
        commits: List of commit dictionaries
        version: Version number
        date: Release date

    Returns:
        Formatted changelog content
    """
    # Categorize all commits
    categories = defaultdict(list)

    for commit in commits:
        category = categorize_commit(commit)
        entry = format_changelog_entry(commit)
        categories[category].append(entry)

    # Build changelog content
    lines = []

    # Version header
    lines.append(f"## [{version}] - {date}")
    lines.append("")

    # Define category order (following Keep a Changelog)
    category_order = [
        'Breaking Changes',
        'Security',
        'Added',
        'Changed',
        'Deprecated',
        'Removed',
        'Fixed',
        'Documentation'
    ]

    # Add each category
    for category in category_order:
        if category in categories and categories[category]:
            lines.append(f"### {category}")
            lines.append("")

            # Add entries (remove duplicates and sort)
            entries = sorted(set(categories[category]))
            for entry in entries:
                lines.append(entry)

            lines.append("")

    return '\n'.join(lines)


@app.command()
def main(
    repo_path: Path = typer.Argument(
        Path.cwd(),
        help="Path to Git repository"
    ),
    version: Optional[str] = typer.Option(
        None,
        "--version",
        "-v",
        help="Version number (e.g., 1.2.0). Auto-detected from tag if not provided."
    ),
    since: Optional[str] = typer.Option(
        None,
        "--since",
        "-s",
        help="Generate changelog since this tag/commit (default: last tag)"
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file (default: CHANGELOG.md in repo root)"
    ),
    prepend: bool = typer.Option(
        True,
        "--prepend/--no-prepend",
        help="Prepend to existing CHANGELOG.md (default: yes)"
    ),
    date: Optional[str] = typer.Option(
        None,
        "--date",
        "-d",
        help="Release date (default: today, format: YYYY-MM-DD)"
    )
):
    """
    Generate CHANGELOG.md from Git commit history.

    This command analyzes your Git commits and generates a properly
    formatted changelog following the Keep a Changelog standard.

    EXAMPLES:

    1. Generate changelog from last tag to now:
       devscripts docs changelog

    2. Generate changelog for specific version:
       devscripts docs changelog --version 1.2.0

    3. Generate changelog since specific tag:
       devscripts docs changelog --since v1.0.0 --version 1.1.0

    4. Generate and save to custom file:
       devscripts docs changelog --output RELEASE_NOTES.md

    5. Generate without prepending to existing file:
       devscripts docs changelog --no-prepend

    COMMIT MESSAGE BEST PRACTICES:

    Follow conventional commits format:
    - feat: New feature
    - fix: Bug fix
    - docs: Documentation changes
    - refactor: Code refactoring
    - perf: Performance improvement
    - test: Test changes
    - breaking: Breaking change

    Examples:
      feat: Add user authentication
      fix: Resolve memory leak in cache
      docs: Update API documentation
      breaking: Remove deprecated endpoints

    HOW IT WORKS:
    1. Analyzes Git history since last tag or specified reference
    2. Categorizes commits based on message patterns
    3. Groups changes by type (Added, Fixed, Changed, etc.)
    4. Formats output following Keep a Changelog standard
    5. Optionally prepends to existing CHANGELOG.md

    OUTPUT FORMAT:
    The generated changelog follows Keep a Changelog format with sections:
    - Breaking Changes: Incompatible changes
    - Security: Security fixes
    - Added: New features
    - Changed: Changes in existing functionality
    - Deprecated: Soon-to-be removed features
    - Removed: Removed features
    - Fixed: Bug fixes
    - Documentation: Documentation changes
    """
    # Validate repository
    if not repo_path.exists():
        typer.echo(f"❌ Error: Directory '{repo_path}' not found", err=True)
        raise typer.Exit(1)

    if not (repo_path / ".git").exists():
        typer.echo(f"❌ Error: '{repo_path}' is not a Git repository", err=True)
        raise typer.Exit(1)

    typer.echo(f"\n📝 Generating changelog for: {repo_path.name}\n")

    # Determine version
    if not version:
        # Try to get from latest tag
        latest_tag = get_latest_tag(repo_path)

        if latest_tag:
            # Increment patch version
            match = re.match(r'v?(\d+)\.(\d+)\.(\d+)', latest_tag)
            if match:
                major, minor, patch = match.groups()
                version = f"{major}.{minor}.{int(patch) + 1}"
            else:
                version = "Unreleased"
        else:
            version = "1.0.0"

    typer.echo(f"Version: {version}")

    # Determine starting point
    if not since:
        since = get_latest_tag(repo_path)
        if since:
            typer.echo(f"Generating changes since: {since}")
        else:
            typer.echo("No previous tags found, using all commits")

    # Get release date
    if not date:
        date = datetime.now().strftime("%Y-%m-%d")

    typer.echo(f"Release date: {date}\n")

    # Get commits
    typer.echo("Analyzing commits...")
    commits = get_commits_since(repo_path, since)

    if not commits:
        typer.echo("❌ No commits found in the specified range", err=True)
        raise typer.Exit(1)

    typer.echo(f"Found {len(commits)} commit(s)")

    # Generate changelog
    typer.echo("Categorizing changes...")
    changelog_content = generate_changelog(commits, version, date)

    # Determine output file
    if not output:
        output = repo_path / "CHANGELOG.md"

    # Handle existing changelog
    existing_content = ""
    if output.exists() and prepend:
        with open(output, 'r') as f:
            existing_content = f.read()

        # Remove the header if it exists (we'll add it back)
        if existing_content.startswith("# Changelog"):
            existing_content = existing_content.split('\n', 1)[1].strip()

    # Build final content
    final_content = "# Changelog\n\n"
    final_content += "All notable changes to this project will be documented in this file.\n\n"
    final_content += "The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),\n"
    final_content += "and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).\n\n"
    final_content += changelog_content

    if existing_content:
        final_content += "\n" + existing_content

    # Write to file
    with open(output, 'w') as f:
        f.write(final_content)

    typer.echo(f"\n✅ Changelog generated successfully!")
    typer.echo(f"📄 Saved to: {output}\n")

    # Show preview
    typer.echo(f"{'='*80}")
    typer.echo("PREVIEW")
    typer.echo(f"{'='*80}\n")

    # Show first 30 lines
    lines = changelog_content.split('\n')
    preview_lines = lines[:30]

    for line in preview_lines:
        typer.echo(line)

    if len(lines) > 30:
        typer.echo(f"\n... and {len(lines) - 30} more lines")

    typer.echo(f"\n{'='*80}\n")


if __name__ == "__main__":
    app()
