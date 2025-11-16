#!/usr/bin/env python3
"""
Port Scanner - Show which processes are using which ports.

This utility helps you identify:
- Which processes are listening on specific ports
- All open ports on your system
- Port conflicts when starting services
- Network service status

HOW IT WORKS:
1. Uses 'lsof' (List Open Files) or 'netstat' to query system for network connections
2. Parses the output to extract port numbers, process IDs, and process names
3. Displays results in a clean, organized table format
4. Can filter by port number, process name, or connection state

COMMON USE CASES:
- "What's running on port 8080?" -> devscripts net show-ports --port 8080
- "Show all listening ports" -> devscripts net show-ports --listening
- "What ports is nginx using?" -> devscripts net show-ports --process nginx
"""

import subprocess
import re
from typing import List, Dict, Optional
import typer
from collections import defaultdict

app = typer.Typer()


def run_command(cmd: List[str]) -> tuple[bool, str, str]:
    """
    Execute a shell command and return results.

    Args:
        cmd: Command and arguments as list

    Returns:
        Tuple of (success, stdout, stderr)
    """
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)


def get_ports_lsof() -> List[Dict[str, str]]:
    """
    Get port information using lsof command.

    lsof shows:
    - Process name and PID
    - Port number (local and remote)
    - Connection state
    - Protocol (TCP/UDP)

    Returns:
        List of dictionaries containing port information
    """
    # Run lsof to get network connections
    # -i: Internet connections only
    # -P: Show port numbers instead of service names
    # -n: Don't resolve hostnames (faster)
    success, stdout, stderr = run_command(["lsof", "-i", "-P", "-n"])

    if not success:
        return []

    ports = []
    lines = stdout.strip().split('\n')[1:]  # Skip header

    for line in lines:
        # Parse lsof output
        # Format: COMMAND PID USER FD TYPE DEVICE SIZE/OFF NODE NAME
        parts = line.split()

        if len(parts) < 9:
            continue

        command = parts[0]
        pid = parts[1]
        user = parts[2]
        node_type = parts[7]  # TCP or UDP
        name = parts[8]  # hostname:port or *:port

        # Extract port from name (format: *:PORT or IP:PORT)
        port_match = re.search(r':(\d+)', name)
        if not port_match:
            continue

        port = port_match.group(1)

        # Determine state (LISTEN, ESTABLISHED, etc.)
        state = parts[9] if len(parts) > 9 else "UNKNOWN"

        ports.append({
            'port': port,
            'protocol': node_type,
            'process': command,
            'pid': pid,
            'user': user,
            'state': state,
            'address': name
        })

    return ports


def get_ports_netstat() -> List[Dict[str, str]]:
    """
    Get port information using netstat command (fallback).

    netstat is more widely available than lsof.

    Returns:
        List of dictionaries containing port information
    """
    # Run netstat
    # -tuln: TCP, UDP, Listening, Numeric
    # -p: Show process info (requires root on some systems)
    success, stdout, stderr = run_command(["netstat", "-tulnp"])

    if not success:
        # Try without -p if permission denied
        success, stdout, stderr = run_command(["netstat", "-tuln"])
        if not success:
            return []

    ports = []
    lines = stdout.strip().split('\n')[2:]  # Skip headers

    for line in lines:
        parts = line.split()

        if len(parts) < 4:
            continue

        protocol = parts[0]
        local_address = parts[3]
        state = parts[5] if len(parts) > 5 else "LISTENING"

        # Extract port from local address (format: 0.0.0.0:PORT or :::PORT)
        port_match = re.search(r':(\d+)$', local_address)
        if not port_match:
            continue

        port = port_match.group(1)

        # Extract process info if available
        process = "unknown"
        pid = "?"

        if len(parts) > 6:
            # Format: PID/process_name
            proc_info = parts[6]
            if '/' in proc_info:
                pid, process = proc_info.split('/', 1)

        ports.append({
            'port': port,
            'protocol': protocol,
            'process': process,
            'pid': pid,
            'user': '?',
            'state': state,
            'address': local_address
        })

    return ports


def get_ports_ss() -> List[Dict[str, str]]:
    """
    Get port information using ss command (modern alternative to netstat).

    ss is faster than netstat and provides similar information.

    Returns:
        List of dictionaries containing port information
    """
    # Run ss command
    # -tulnp: TCP, UDP, Listening, Numeric, Process
    success, stdout, stderr = run_command(["ss", "-tulnp"])

    if not success:
        return []

    ports = []
    lines = stdout.strip().split('\n')[1:]  # Skip header

    for line in lines:
        parts = line.split()

        if len(parts) < 5:
            continue

        protocol = parts[0]
        state = parts[1]
        local_address = parts[4]

        # Extract port from local address
        port_match = re.search(r':(\d+)$', local_address)
        if not port_match:
            continue

        port = port_match.group(1)

        # Extract process info
        process = "unknown"
        pid = "?"

        if len(parts) > 6:
            # Format: users:(("process",pid=123,fd=4))
            proc_match = re.search(r'"([^"]+)",pid=(\d+)', parts[6])
            if proc_match:
                process = proc_match.group(1)
                pid = proc_match.group(2)

        ports.append({
            'port': port,
            'protocol': protocol,
            'process': process,
            'pid': pid,
            'user': '?',
            'state': state,
            'address': local_address
        })

    return ports


@app.command()
def main(
    port: Optional[int] = typer.Option(
        None,
        "--port",
        "-p",
        help="Filter by specific port number"
    ),
    process: Optional[str] = typer.Option(
        None,
        "--process",
        help="Filter by process name (partial match)"
    ),
    listening: bool = typer.Option(
        False,
        "--listening",
        "-l",
        help="Show only listening ports"
    ),
    tcp_only: bool = typer.Option(
        False,
        "--tcp",
        help="Show only TCP ports"
    ),
    udp_only: bool = typer.Option(
        False,
        "--udp",
        help="Show only UDP ports"
    ),
    sort_by: str = typer.Option(
        "port",
        "--sort",
        "-s",
        help="Sort by: port, process, pid (default: port)"
    )
):
    """
    Show which processes are using which ports.

    This command helps you identify port usage on your system,
    diagnose port conflicts, and see what services are running.

    EXAMPLES:

    1. Show all open ports:
       devscripts net show-ports

    2. Check what's using port 8080:
       devscripts net show-ports --port 8080

    3. Show all ports used by nginx:
       devscripts net show-ports --process nginx

    4. Show only listening TCP ports:
       devscripts net show-ports --listening --tcp

    5. Sort by process name:
       devscripts net show-ports --sort process

    HOW IT WORKS:
    - Tries to use 'lsof' first (most detailed information)
    - Falls back to 'ss' (modern, fast)
    - Falls back to 'netstat' (widely available)
    - Parses output and displays in organized table

    NOTE: Some information (like process names) may require root privileges.
    """
    typer.echo("\n🔍 Scanning for open ports...\n")

    # Try different commands in order of preference
    ports = []

    # Try lsof first (most detailed)
    ports = get_ports_lsof()
    method = "lsof"

    # Fall back to ss
    if not ports:
        ports = get_ports_ss()
        method = "ss"

    # Fall back to netstat
    if not ports:
        ports = get_ports_netstat()
        method = "netstat"

    if not ports:
        typer.echo("❌ Could not retrieve port information.", err=True)
        typer.echo("Try installing: lsof, ss, or netstat", err=True)
        raise typer.Exit(1)

    # Apply filters
    filtered_ports = ports

    # Filter by port number
    if port is not None:
        filtered_ports = [p for p in filtered_ports if p['port'] == str(port)]

    # Filter by process name
    if process:
        filtered_ports = [
            p for p in filtered_ports
            if process.lower() in p['process'].lower()
        ]

    # Filter by listening state
    if listening:
        filtered_ports = [
            p for p in filtered_ports
            if 'LISTEN' in p['state'].upper()
        ]

    # Filter by protocol
    if tcp_only:
        filtered_ports = [
            p for p in filtered_ports
            if 'TCP' in p['protocol'].upper()
        ]

    if udp_only:
        filtered_ports = [
            p for p in filtered_ports
            if 'UDP' in p['protocol'].upper()
        ]

    if not filtered_ports:
        typer.echo("No ports found matching the criteria.")
        return

    # Sort results
    sort_key = {
        'port': lambda x: int(x['port']),
        'process': lambda x: x['process'].lower(),
        'pid': lambda x: int(x['pid']) if x['pid'].isdigit() else 0
    }.get(sort_by, lambda x: int(x['port']))

    filtered_ports.sort(key=sort_key)

    # Group by port for better display
    ports_by_number = defaultdict(list)
    for p in filtered_ports:
        ports_by_number[p['port']].append(p)

    # Display results
    typer.echo(f"{'='*90}")
    typer.echo(f"PORT USAGE REPORT (using {method})")
    typer.echo(f"{'='*90}\n")

    typer.echo(f"{'PORT':<8} {'PROTOCOL':<10} {'STATE':<15} {'PID':<8} {'PROCESS':<20} {'USER':<10}")
    typer.echo(f"{'-'*90}")

    for port_num in sorted(ports_by_number.keys(), key=int):
        port_entries = ports_by_number[port_num]

        for entry in port_entries:
            typer.echo(
                f"{entry['port']:<8} "
                f"{entry['protocol']:<10} "
                f"{entry['state']:<15} "
                f"{entry['pid']:<8} "
                f"{entry['process'][:20]:<20} "
                f"{entry['user']:<10}"
            )

    typer.echo(f"\n{'-'*90}")
    typer.echo(f"Total: {len(filtered_ports)} connection(s) on {len(ports_by_number)} port(s)")
    typer.echo(f"{'-'*90}\n")

    # Show helpful tips
    if not port and not process:
        typer.echo("💡 TIP: Use --port to check a specific port or --process to filter by name")


if __name__ == "__main__":
    app()
