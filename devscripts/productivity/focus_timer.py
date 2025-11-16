#!/usr/bin/env python3
"""
Terminal Pomodoro productivity timer.
Stay focused with the Pomodoro Technique right in your terminal.
"""

import time
import sys
from datetime import datetime, timedelta
from typing import Optional
import typer

app = typer.Typer()


def clear_line():
    """Clear the current terminal line."""
    sys.stdout.write('\r')
    sys.stdout.write(' ' * 80)
    sys.stdout.write('\r')
    sys.stdout.flush()


def format_time(seconds: int) -> str:
    """Format seconds as MM:SS."""
    minutes = seconds // 60
    secs = seconds % 60
    return f"{minutes:02d}:{secs:02d}"


def play_alert():
    """Play an alert sound (terminal bell)."""
    sys.stdout.write('\a')
    sys.stdout.flush()


def run_timer(duration_minutes: int, label: str, break_after: bool = False):
    """
    Run a timer for specified duration.

    Args:
        duration_minutes: Duration in minutes
        label: Label for this timer phase
        break_after: Whether a break follows this timer
    """
    total_seconds = duration_minutes * 60
    end_time = datetime.now() + timedelta(seconds=total_seconds)

    try:
        while True:
            remaining = (end_time - datetime.now()).total_seconds()

            if remaining <= 0:
                break

            # Display timer
            clear_line()
            progress = int((1 - remaining / total_seconds) * 20)
            bar = '█' * progress + '░' * (20 - progress)

            sys.stdout.write(
                f"🍅 {label}: [{bar}] {format_time(int(remaining))} "
            )
            sys.stdout.flush()

            time.sleep(1)

    except KeyboardInterrupt:
        clear_line()
        raise

    # Timer completed
    clear_line()
    sys.stdout.write(f"✓ {label} completed!\n")
    sys.stdout.flush()

    # Alert
    for _ in range(3):
        play_alert()
        time.sleep(0.3)


@app.command()
def main(
    work_duration: int = typer.Option(
        25,
        "--work",
        "-w",
        help="Work session duration in minutes"
    ),
    short_break: int = typer.Option(
        5,
        "--short-break",
        "-s",
        help="Short break duration in minutes"
    ),
    long_break: int = typer.Option(
        15,
        "--long-break",
        "-l",
        help="Long break duration in minutes"
    ),
    cycles: int = typer.Option(
        4,
        "--cycles",
        "-c",
        help="Number of work cycles before long break"
    ),
    rounds: int = typer.Option(
        1,
        "--rounds",
        "-r",
        help="Number of complete rounds to run"
    ),
    auto_start_breaks: bool = typer.Option(
        False,
        "--auto-breaks",
        help="Automatically start breaks without confirmation"
    )
):
    """
    Pomodoro timer for focused work sessions.

    Examples:
        # Standard 25-minute Pomodoro
        devscripts productivity focus-timer

        # Custom work and break durations
        devscripts productivity focus-timer --work 50 --short-break 10

        # Run 2 complete rounds with auto-start breaks
        devscripts productivity focus-timer --rounds 2 --auto-breaks
    """
    typer.echo("\n🍅 Pomodoro Focus Timer\n")
    typer.echo(f"{'='*60}")
    typer.echo(f"Work session: {work_duration} minutes")
    typer.echo(f"Short break: {short_break} minutes")
    typer.echo(f"Long break: {long_break} minutes")
    typer.echo(f"Cycles before long break: {cycles}")
    typer.echo(f"Rounds: {rounds}")
    typer.echo(f"{'='*60}\n")

    try:
        for round_num in range(1, rounds + 1):
            if rounds > 1:
                typer.echo(f"\n🎯 Starting Round {round_num}/{rounds}\n")

            for cycle in range(1, cycles + 1):
                # Work session
                typer.echo(f"\n💼 Work Session {cycle}/{cycles}")
                typer.echo("Focus on your task...\n")

                run_timer(work_duration, f"Work {cycle}/{cycles}")

                # Break session
                if cycle < cycles:
                    # Short break
                    typer.echo(f"\n☕ Short Break")

                    if not auto_start_breaks:
                        typer.confirm("Ready for break?", default=True, abort=True)

                    typer.echo("Take a short break...\n")
                    run_timer(short_break, "Short Break")

                else:
                    # Long break (after completing all cycles)
                    typer.echo(f"\n🌴 Long Break")

                    if not auto_start_breaks:
                        typer.confirm("Ready for long break?", default=True, abort=True)

                    typer.echo("Take a long break...\n")
                    run_timer(long_break, "Long Break")

            # Round completed
            if round_num < rounds:
                typer.echo(f"\n{'='*60}")
                typer.echo(f"✓ Round {round_num} completed!")
                typer.echo(f"{'='*60}\n")

                if not auto_start_breaks:
                    typer.confirm("Ready for next round?", default=True, abort=True)

        # All rounds completed
        typer.echo(f"\n{'='*60}")
        typer.echo("🎉 All rounds completed! Great work!")
        typer.echo(f"Total work time: {work_duration * cycles * rounds} minutes")
        typer.echo(f"{'='*60}\n")

    except (KeyboardInterrupt, typer.Abort):
        typer.echo("\n\n⏸️  Timer stopped")
        raise typer.Exit(0)


if __name__ == "__main__":
    app()
