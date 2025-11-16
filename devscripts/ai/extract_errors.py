#!/usr/bin/env python3
"""
Extract and summarize errors from log files.
Helps identify patterns and common issues in application logs.
"""

import re
from pathlib import Path
from collections import Counter
from typing import Optional, List
import typer

app = typer.Typer()


# Common error patterns
ERROR_PATTERNS = [
    (r'ERROR:?\s*(.+)', 'ERROR'),
    (r'FATAL:?\s*(.+)', 'FATAL'),
    (r'CRITICAL:?\s*(.+)', 'CRITICAL'),
    (r'Exception:?\s*(.+)', 'EXCEPTION'),
    (r'Traceback.*?(?=\n\n|\Z)', 'TRACEBACK'),
    (r'(?:error|fail|failed).*', 'GENERIC_ERROR'),
]

# Common stack trace patterns
STACK_TRACE_PATTERNS = [
    r'at\s+[\w.]+\([^)]+\)',  # Java/JavaScript
    r'File\s+"[^"]+",\s+line\s+\d+',  # Python
    r'\w+Error:\s+.+',  # General error messages
]


def extract_errors(log_content: str, min_occurrences: int = 1) -> dict:
    """
    Extract errors from log content.

    Returns:
        Dictionary with error statistics
    """
    errors = {
        'total_lines': 0,
        'error_lines': [],
        'error_types': Counter(),
        'error_messages': Counter(),
        'stack_traces': []
    }

    lines = log_content.split('\n')
    errors['total_lines'] = len(lines)

    for i, line in enumerate(lines):
        # Check each error pattern
        for pattern, error_type in ERROR_PATTERNS:
            match = re.search(pattern, line, re.IGNORECASE)

            if match:
                errors['error_lines'].append((i + 1, line))
                errors['error_types'][error_type] += 1

                # Extract error message
                try:
                    message = match.group(1).strip() if match.groups() else line.strip()
                    # Normalize message (remove timestamps, paths, etc.)
                    normalized = re.sub(r'\d{4}-\d{2}-\d{2}', 'DATE', message)
                    normalized = re.sub(r'\d+', 'NUM', normalized)
                    normalized = re.sub(r'/[\w/.-]+', 'PATH', normalized)

                    errors['error_messages'][normalized[:200]] += 1
                except:
                    pass

                break

    # Filter by minimum occurrences
    if min_occurrences > 1:
        errors['error_messages'] = Counter({
            msg: count for msg, count in errors['error_messages'].items()
            if count >= min_occurrences
        })

    return errors


def format_summary(errors: dict, top_n: int = 10) -> str:
    """Format error summary as a string."""
    lines = []

    lines.append("="*80)
    lines.append("LOG ERROR SUMMARY")
    lines.append("="*80)
    lines.append("")

    # Overall statistics
    lines.append(f"Total lines analyzed: {errors['total_lines']:,}")
    lines.append(f"Error lines found: {len(errors['error_lines']):,}")
    if errors['total_lines'] > 0:
        error_rate = (len(errors['error_lines']) / errors['total_lines']) * 100
        lines.append(f"Error rate: {error_rate:.2f}%")
    lines.append("")

    # Error types
    if errors['error_types']:
        lines.append("Error Types:")
        lines.append("-" * 80)
        for error_type, count in errors['error_types'].most_common():
            lines.append(f"  {error_type:<20} {count:>10,} occurrences")
        lines.append("")

    # Most common error messages
    if errors['error_messages']:
        lines.append(f"Top {top_n} Most Common Error Messages:")
        lines.append("-" * 80)

        for i, (message, count) in enumerate(errors['error_messages'].most_common(top_n), 1):
            lines.append(f"\n{i}. [{count} occurrences]")
            lines.append(f"   {message}")

    lines.append("")
    lines.append("="*80)

    return '\n'.join(lines)


@app.command()
def main(
    log_file: Path = typer.Argument(
        ...,
        help="Path to log file"
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file for summary (default: stdout)"
    ),
    top_n: int = typer.Option(
        10,
        "--top",
        "-t",
        help="Number of top error messages to show"
    ),
    min_occurrences: int = typer.Option(
        1,
        "--min-occurrences",
        "-m",
        help="Minimum occurrences to include in summary"
    ),
    context_lines: int = typer.Option(
        0,
        "--context",
        "-c",
        help="Number of context lines to show around each error"
    ),
    show_all_errors: bool = typer.Option(
        False,
        "--all",
        "-a",
        help="Show all error lines (warning: may be very long)"
    )
):
    """
    Extract and summarize errors from log files.

    Examples:
        # Analyze log file
        devscripts ai extract-errors /var/log/app.log

        # Save summary to file
        devscripts ai extract-errors app.log --output errors_summary.txt

        # Show top 20 errors with minimum 5 occurrences
        devscripts ai extract-errors app.log --top 20 --min-occurrences 5

        # Show all error lines with context
        devscripts ai extract-errors app.log --all --context 2
    """
    if not log_file.exists():
        typer.echo(f"Error: Log file '{log_file}' not found", err=True)
        raise typer.Exit(1)

    typer.echo(f"\n📋 Analyzing log file: {log_file}\n")

    # Read log file
    try:
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            log_content = f.read()
    except Exception as e:
        typer.echo(f"Error reading log file: {e}", err=True)
        raise typer.Exit(1)

    # Extract errors
    typer.echo("Extracting errors...")
    errors = extract_errors(log_content, min_occurrences)

    # Format summary
    summary = format_summary(errors, top_n)

    # Output summary
    if output:
        try:
            with open(output, 'w') as f:
                f.write(summary)

            typer.echo(f"\n✓ Summary written to: {output}\n")

            # Also show on stdout
            typer.echo(summary)

        except Exception as e:
            typer.echo(f"Error writing output file: {e}", err=True)
            raise typer.Exit(1)
    else:
        typer.echo(summary)

    # Show all error lines if requested
    if show_all_errors and errors['error_lines']:
        typer.echo("\n" + "="*80)
        typer.echo("ALL ERROR LINES")
        typer.echo("="*80 + "\n")

        # Read lines for context
        all_lines = log_content.split('\n')

        for line_num, error_line in errors['error_lines'][:100]:  # Limit to first 100
            typer.echo(f"\nLine {line_num}:")

            # Show context if requested
            if context_lines > 0:
                start_line = max(0, line_num - context_lines - 1)
                end_line = min(len(all_lines), line_num + context_lines)

                for i in range(start_line, end_line):
                    prefix = ">>> " if i == line_num - 1 else "    "
                    typer.echo(f"{prefix}{all_lines[i]}")
            else:
                typer.echo(f">>> {error_line}")

        if len(errors['error_lines']) > 100:
            typer.echo(f"\n... and {len(errors['error_lines']) - 100} more error lines")

    typer.echo()


if __name__ == "__main__":
    app()
