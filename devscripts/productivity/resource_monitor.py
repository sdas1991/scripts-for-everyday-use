#!/usr/bin/env python3
"""
Quick system resource monitor.
Monitor CPU, memory, and processes from the terminal.
"""

import subprocess
import sys
import time
from typing import Optional
import typer

app = typer.Typer()


def get_system_info() -> dict:
    """Get system resource information."""
    info = {}

    try:
        # CPU usage
        cpu_result = subprocess.run(
            ["ps", "-eo", "%cpu", "--no-headers"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if cpu_result.returncode == 0:
            cpu_values = [float(x.strip()) for x in cpu_result.stdout.strip().split('\n') if x.strip()]
            info['cpu_total'] = sum(cpu_values)
            info['cpu_count'] = len(cpu_values)

        # Memory usage
        mem_result = subprocess.run(
            ["free", "-m"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if mem_result.returncode == 0:
            lines = mem_result.stdout.strip().split('\n')
            if len(lines) >= 2:
                mem_line = lines[1].split()
                if len(mem_line) >= 3:
                    info['mem_total'] = int(mem_line[1])
                    info['mem_used'] = int(mem_line[2])
                    info['mem_percent'] = (info['mem_used'] / info['mem_total']) * 100

        # Top processes by CPU
        top_cpu_result = subprocess.run(
            ["ps", "-eo", "pid,comm,%cpu,%mem", "--sort=-%cpu"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if top_cpu_result.returncode == 0:
            lines = top_cpu_result.stdout.strip().split('\n')[1:11]  # Top 10
            info['top_cpu'] = lines

        # Top processes by memory
        top_mem_result = subprocess.run(
            ["ps", "-eo", "pid,comm,%cpu,%mem", "--sort=-%mem"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if top_mem_result.returncode == 0:
            lines = top_mem_result.stdout.strip().split('\n')[1:11]  # Top 10
            info['top_mem'] = lines

    except Exception as e:
        typer.echo(f"Error getting system info: {e}", err=True)

    return info


def display_resources(info: dict):
    """Display system resource information."""
    # Clear screen
    sys.stdout.write('\033[2J\033[H')

    typer.echo(f"{'='*80}")
    typer.echo(f"System Resource Monitor - {time.strftime('%Y-%m-%d %H:%M:%S')}")
    typer.echo(f"{'='*80}\n")

    # CPU
    if 'cpu_total' in info:
        cpu_bar_length = int(min(info['cpu_total'], 100) / 5)
        cpu_bar = '█' * cpu_bar_length + '░' * (20 - cpu_bar_length)
        typer.echo(f"CPU Usage: [{cpu_bar}] {info['cpu_total']:.1f}%\n")

    # Memory
    if 'mem_percent' in info:
        mem_bar_length = int(info['mem_percent'] / 5)
        mem_bar = '█' * mem_bar_length + '░' * (20 - mem_bar_length)
        typer.echo(f"Memory:    [{mem_bar}] {info['mem_percent']:.1f}%")
        typer.echo(f"           {info['mem_used']} MB / {info['mem_total']} MB\n")

    # Top processes by CPU
    if 'top_cpu' in info:
        typer.echo(f"{'='*80}")
        typer.echo("Top Processes by CPU")
        typer.echo(f"{'='*80}")
        typer.echo(f"{'PID':<10} {'COMMAND':<30} {'%CPU':<10} {'%MEM':<10}")
        typer.echo(f"{'-'*80}")

        for line in info['top_cpu'][:10]:
            parts = line.split(None, 3)
            if len(parts) >= 4:
                pid, cmd, cpu, mem = parts
                typer.echo(f"{pid:<10} {cmd[:30]:<30} {cpu:<10} {mem:<10}")

    typer.echo(f"\n{'='*80}")
    typer.echo("Press Ctrl+C to exit")
    typer.echo(f"{'='*80}")


@app.command()
def main(
    interval: int = typer.Option(
        2,
        "--interval",
        "-i",
        help="Update interval in seconds"
    ),
    iterations: Optional[int] = typer.Option(
        None,
        "--iterations",
        "-n",
        help="Number of iterations (default: infinite)"
    ),
    simple: bool = typer.Option(
        False,
        "--simple",
        "-s",
        help="Simple output without clearing screen"
    )
):
    """
    Monitor system resources in real-time.

    Examples:
        # Monitor with 2-second updates
        devscripts productivity resource-monitor

        # Monitor with 5-second updates
        devscripts productivity resource-monitor --interval 5

        # Run for 10 iterations
        devscripts productivity resource-monitor --iterations 10

        # Simple output mode
        devscripts productivity resource-monitor --simple
    """
    iteration = 0

    try:
        while True:
            if iterations and iteration >= iterations:
                break

            info = get_system_info()

            if simple:
                # Simple output
                typer.echo(f"\n[{time.strftime('%H:%M:%S')}]")
                if 'cpu_total' in info:
                    typer.echo(f"CPU: {info['cpu_total']:.1f}%")
                if 'mem_percent' in info:
                    typer.echo(f"Memory: {info['mem_percent']:.1f}% ({info['mem_used']}/{info['mem_total']} MB)")
            else:
                # Full display
                display_resources(info)

            iteration += 1

            if iterations is None or iteration < iterations:
                time.sleep(interval)

    except KeyboardInterrupt:
        typer.echo("\n\nMonitoring stopped")
        raise typer.Exit(0)


if __name__ == "__main__":
    app()
