#!/usr/bin/env python3
"""
Clean up failed or evicted Kubernetes pods.
Keep your cluster tidy by removing pods in error states.
"""

import subprocess
from typing import List, Optional
import typer

app = typer.Typer()


def run_kubectl(cmd: list) -> tuple[bool, str, str]:
    """Run kubectl command and return result."""
    try:
        result = subprocess.run(
            ["kubectl"] + cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)


def get_pods_by_status(namespace: str, field_selector: str) -> List[str]:
    """Get list of pods matching a status."""
    success, stdout, stderr = run_kubectl([
        "get", "pods",
        "-n", namespace,
        "--field-selector", field_selector,
        "-o", "jsonpath={.items[*].metadata.name}"
    ])

    if not success:
        return []

    pods = stdout.strip().split()
    return [p for p in pods if p]


@app.command()
def main(
    namespace: str = typer.Option(
        "default",
        "--namespace",
        "-n",
        help="Kubernetes namespace (use 'all' for all namespaces)"
    ),
    failed: bool = typer.Option(
        True,
        "--failed/--no-failed",
        help="Delete pods in Failed status"
    ),
    evicted: bool = typer.Option(
        True,
        "--evicted/--no-evicted",
        help="Delete evicted pods"
    ),
    succeeded: bool = typer.Option(
        False,
        "--succeeded",
        help="Delete pods in Succeeded status (completed jobs)"
    ),
    unknown: bool = typer.Option(
        False,
        "--unknown",
        help="Delete pods in Unknown status"
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Skip confirmation prompt"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be deleted without actually deleting"
    )
):
    """
    Clean up failed, evicted, or completed Kubernetes pods.

    Examples:
        # Delete failed and evicted pods in default namespace
        devscripts k8s cleanup-pods

        # Delete failed pods in all namespaces
        devscripts k8s cleanup-pods --namespace all

        # Delete succeeded pods (completed jobs)
        devscripts k8s cleanup-pods --succeeded

        # Dry run to see what would be deleted
        devscripts k8s cleanup-pods --dry-run
    """
    # Collect pods to delete
    pods_to_delete = []
    namespace_arg = namespace

    # Determine namespace argument for kubectl
    if namespace == "all":
        namespace_arg = "--all-namespaces"
        ns_flag = ["-A"]
    else:
        ns_flag = ["-n", namespace]

    typer.echo(f"Searching for pods to clean up...\n")

    # Get pods in different states
    statuses_to_check = []

    if failed:
        statuses_to_check.append(("Failed", "status.phase=Failed"))

    if evicted:
        # Evicted pods have a reason of "Evicted"
        success, stdout, stderr = run_kubectl(
            ["get", "pods"] + ns_flag +
            ["-o", "jsonpath={.items[?(@.status.reason=='Evicted')].metadata.name}"]
        )
        if success and stdout.strip():
            evicted_pods = stdout.strip().split()
            for pod in evicted_pods:
                pods_to_delete.append(("Evicted", pod))

    if succeeded:
        statuses_to_check.append(("Succeeded", "status.phase=Succeeded"))

    if unknown:
        statuses_to_check.append(("Unknown", "status.phase=Unknown"))

    # Get pods for each status
    for status_name, field_selector in statuses_to_check:
        if namespace == "all":
            # For all namespaces, we need to handle differently
            success, stdout, stderr = run_kubectl(
                ["get", "pods", "-A",
                 "--field-selector", field_selector,
                 "-o", "custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name",
                 "--no-headers"]
            )

            if success and stdout.strip():
                for line in stdout.strip().split('\n'):
                    parts = line.split()
                    if len(parts) == 2:
                        ns, pod_name = parts
                        pods_to_delete.append((status_name, f"{ns}/{pod_name}"))
        else:
            pods = get_pods_by_status(namespace, field_selector)
            for pod in pods:
                pods_to_delete.append((status_name, pod))

    if not pods_to_delete:
        typer.echo("✓ No pods to clean up")
        return

    # Display pods to delete
    typer.echo(f"Found {len(pods_to_delete)} pod(s) to delete:\n")

    status_counts = {}
    for status, pod in pods_to_delete:
        status_counts[status] = status_counts.get(status, 0) + 1
        typer.echo(f"  [{status}] {pod}")

    typer.echo(f"\nSummary:")
    for status, count in status_counts.items():
        typer.echo(f"  {status}: {count}")

    if dry_run:
        typer.echo(f"\n{'='*50}")
        typer.echo("DRY RUN - No pods were deleted")
        typer.echo(f"{'='*50}")
        return

    # Confirm deletion
    if not force:
        typer.echo()
        confirm = typer.confirm("Delete these pods?")
        if not confirm:
            typer.echo("Cleanup cancelled")
            raise typer.Exit(0)

    # Delete pods
    typer.echo(f"\n🗑️  Deleting pods...\n")

    deleted_count = 0
    failed_count = 0

    for status, pod in pods_to_delete:
        # Handle all-namespaces format (namespace/pod)
        if '/' in pod and namespace == "all":
            ns, pod_name = pod.split('/')
            delete_cmd = ["delete", "pod", pod_name, "-n", ns]
        else:
            delete_cmd = ["delete", "pod", pod, "-n", namespace]

        success, stdout, stderr = run_kubectl(delete_cmd)

        if success:
            deleted_count += 1
            typer.echo(f"✓ Deleted {pod}")
        else:
            failed_count += 1
            typer.echo(f"✗ Failed to delete {pod}: {stderr}")

    # Summary
    typer.echo(f"\n{'='*50}")
    typer.echo(f"Deleted: {deleted_count}, Failed: {failed_count}")
    typer.echo(f"{'='*50}")

    if failed_count > 0:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
