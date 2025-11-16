#!/usr/bin/env python3
"""
Duplicate File Finder - Find and remove duplicate files to reclaim disk space.

This utility helps you:
- Find duplicate files based on content (not just filename)
- Compare files using MD5/SHA256 hashing for accuracy
- Preview duplicates before deletion
- Safely remove duplicates with dry-run mode
- Reclaim significant disk space

HOW IT WORKS:
1. Scans directory recursively for all files
2. Groups files by size (quick pre-filter)
3. Calculates hash (MD5 or SHA256) for files with same size
4. Identifies duplicate files with identical hashes
5. Keeps one copy, marks others for deletion
6. Optionally removes duplicates or shows report

HASH ALGORITHMS:
- MD5: Fast, good for most cases (collision risk is low for file comparison)
- SHA256: More secure, slower, better for critical data

DUPLICATE DETECTION STRATEGY:
1. First pass: Group files by size (fast)
2. Second pass: Calculate hash only for files with same size (efficient)
3. Files with same hash = duplicates

SAFETY FEATURES:
- Dry-run mode by default
- Always keeps one copy of each file
- Detailed preview before deletion
- Confirms before removing files
- Can specify which copy to keep (oldest, newest, shortest path)

COMMON USE CASES:
- Clean up Downloads folder
- Find duplicate photos/videos
- Identify redundant backups
- Reclaim disk space
- Organize media libraries
"""

import hashlib
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional
from collections import defaultdict
import typer

app = typer.Typer()


def calculate_file_hash(file_path: Path, algorithm: str = 'md5') -> str:
    """
    Calculate hash of a file.

    Uses chunked reading to handle large files efficiently.

    Args:
        file_path: Path to file
        algorithm: Hash algorithm ('md5' or 'sha256')

    Returns:
        Hexadecimal hash string
    """
    # Choose hash algorithm
    if algorithm == 'sha256':
        hasher = hashlib.sha256()
    else:
        hasher = hashlib.md5()

    # Read file in chunks (64KB at a time)
    chunk_size = 65536

    try:
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                hasher.update(chunk)

        return hasher.hexdigest()

    except (IOError, OSError) as e:
        # Return empty hash if file cannot be read
        return ""


def find_duplicates(
    directory: Path,
    algorithm: str = 'md5',
    min_size: int = 0,
    extensions: Optional[Set[str]] = None
) -> Dict[str, List[Path]]:
    """
    Find duplicate files in a directory.

    Strategy:
    1. Group files by size (files with different sizes cannot be duplicates)
    2. For files with same size, calculate hash
    3. Files with same hash are duplicates

    Args:
        directory: Directory to scan
        algorithm: Hash algorithm to use
        min_size: Minimum file size to consider (bytes)
        extensions: Set of file extensions to include (e.g., {'.jpg', '.png'})

    Returns:
        Dictionary mapping hash to list of duplicate file paths
    """
    # Step 1: Group files by size
    files_by_size = defaultdict(list)

    # Scan directory recursively
    for file_path in directory.rglob('*'):
        # Skip directories
        if not file_path.is_file():
            continue

        # Skip files below minimum size
        try:
            size = file_path.stat().st_size

            if size < min_size:
                continue
        except OSError:
            continue

        # Filter by extension if specified
        if extensions and file_path.suffix.lower() not in extensions:
            continue

        # Group by size
        files_by_size[size].append(file_path)

    # Step 2: Calculate hashes for files with same size
    # (Only these can potentially be duplicates)
    files_by_hash = defaultdict(list)

    # Count files to process
    total_files = sum(
        len(files) for size, files in files_by_size.items()
        if len(files) > 1
    )

    processed = 0

    for size, file_list in files_by_size.items():
        # Skip size groups with only one file (no duplicates possible)
        if len(file_list) < 2:
            continue

        # Calculate hash for each file in this size group
        for file_path in file_list:
            file_hash = calculate_file_hash(file_path, algorithm)

            if file_hash:  # Only add if hash was successfully calculated
                files_by_hash[file_hash].append(file_path)

            processed += 1

            # Progress indicator (every 100 files)
            if processed % 100 == 0:
                typer.echo(f"  Processed {processed}/{total_files} potential duplicates...", err=False)

    # Step 3: Filter to only keep hashes with multiple files (duplicates)
    duplicates = {
        file_hash: file_list
        for file_hash, file_list in files_by_hash.items()
        if len(file_list) > 1
    }

    return duplicates


def format_size(bytes: int) -> str:
    """
    Format bytes to human-readable size.

    Args:
        bytes: Size in bytes

    Returns:
        Formatted string (e.g., "1.5 MB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes < 1024.0:
            return f"{bytes:.2f} {unit}"
        bytes /= 1024.0

    return f"{bytes:.2f} PB"


@app.command()
def main(
    directory: Path = typer.Argument(
        Path.cwd(),
        help="Directory to scan for duplicates"
    ),
    delete: bool = typer.Option(
        False,
        "--delete",
        "-d",
        help="Delete duplicate files (keeps one copy)"
    ),
    keep_strategy: str = typer.Option(
        "first",
        "--keep",
        "-k",
        help="Which copy to keep: first, oldest, newest, shortest (path)"
    ),
    min_size: int = typer.Option(
        1024,
        "--min-size",
        help="Minimum file size in bytes (default: 1KB)"
    ),
    algorithm: str = typer.Option(
        "md5",
        "--algorithm",
        "-a",
        help="Hash algorithm: md5 (fast) or sha256 (secure)"
    ),
    extensions: Optional[str] = typer.Option(
        None,
        "--extensions",
        "-e",
        help="File extensions to check (comma-separated, e.g., '.jpg,.png,.mp4')"
    ),
    interactive: bool = typer.Option(
        False,
        "--interactive",
        "-i",
        help="Interactively choose which files to delete"
    )
):
    """
    Find and remove duplicate files.

    This command scans a directory for duplicate files based on content
    (using file hashing), not just filename. It can identify duplicates
    even if they have different names.

    EXAMPLES:

    1. Find duplicates in current directory:
       devscripts files deduplicate

    2. Find duplicates in Downloads folder:
       devscripts files deduplicate ~/Downloads

    3. Preview duplicates (dry run):
       devscripts files deduplicate ~/Downloads

    4. Delete duplicates (keeps one copy):
       devscripts files deduplicate ~/Downloads --delete

    5. Only check image files:
       devscripts files deduplicate ~/Pictures --extensions .jpg,.jpeg,.png

    6. Use SHA256 for more secure hashing:
       devscripts files deduplicate ~/Documents --algorithm sha256

    7. Keep oldest file from each duplicate group:
       devscripts files deduplicate ~/Downloads --delete --keep oldest

    8. Interactive deletion (choose which to delete):
       devscripts files deduplicate ~/Downloads --delete --interactive

    KEEP STRATEGIES:
    - first: Keep first file encountered (default)
    - oldest: Keep file with oldest modification time
    - newest: Keep file with newest modification time
    - shortest: Keep file with shortest path (closest to root)

    HOW IT WORKS:
    1. Scans directory recursively for all files
    2. Groups files by size (quick pre-filter)
    3. Calculates MD5/SHA256 hash for files with same size
    4. Identifies duplicates (files with identical hash)
    5. Keeps one copy based on strategy
    6. Optionally removes duplicate files

    SAFETY FEATURES:
    - Dry-run mode by default (use --delete to actually remove files)
    - Always keeps at least one copy of each file
    - Shows preview of what will be deleted
    - Asks for confirmation before deletion
    - Skips files that cannot be read/deleted

    DISK SPACE CALCULATION:
    The tool calculates how much space can be reclaimed by removing
    duplicates. For each group of duplicates, it sums the size of all
    but one file (the one that will be kept).
    """
    if not directory.exists():
        typer.echo(f"❌ Error: Directory '{directory}' not found", err=True)
        raise typer.Exit(1)

    # Validate algorithm
    if algorithm not in ['md5', 'sha256']:
        typer.echo(f"❌ Error: Invalid algorithm '{algorithm}'. Use 'md5' or 'sha256'", err=True)
        raise typer.Exit(1)

    # Parse extensions
    ext_set = None
    if extensions:
        ext_set = {ext.strip().lower() if ext.startswith('.') else f'.{ext.strip().lower()}'
                   for ext in extensions.split(',')}

    typer.echo(f"\n🔍 Scanning for duplicate files in: {directory}\n")

    if ext_set:
        typer.echo(f"File types: {', '.join(ext_set)}")

    typer.echo(f"Hash algorithm: {algorithm.upper()}")
    typer.echo(f"Minimum size: {format_size(min_size)}")
    typer.echo()

    # Find duplicates
    typer.echo("Scanning files...")
    duplicates = find_duplicates(directory, algorithm, min_size, ext_set)

    if not duplicates:
        typer.echo("\n✅ No duplicate files found!")
        return

    # Calculate statistics
    total_duplicates = sum(len(files) - 1 for files in duplicates.values())
    total_groups = len(duplicates)
    total_wasted_space = sum(
        file_path.stat().st_size * (len(file_list) - 1)
        for file_list in duplicates.values()
        for file_path in [file_list[0]]  # Just get size from first file
    )

    # Display summary
    typer.echo(f"\n{'='*80}")
    typer.echo("DUPLICATE FILES FOUND")
    typer.echo(f"{'='*80}")
    typer.echo(f"Duplicate groups: {total_groups}")
    typer.echo(f"Duplicate files: {total_duplicates}")
    typer.echo(f"Wasted space: {format_size(total_wasted_space)}")
    typer.echo(f"{'='*80}\n")

    # Display duplicates
    for i, (file_hash, file_list) in enumerate(duplicates.items(), 1):
        # Calculate size (all files in group have same size)
        file_size = file_list[0].stat().st_size

        typer.echo(f"\n[Group {i}] - {len(file_list)} copies - {format_size(file_size)} each")
        typer.echo(f"Hash: {file_hash[:16]}...")

        for j, file_path in enumerate(file_list, 1):
            # Get file modification time
            mtime = file_path.stat().st_mtime

            # Show which file will be kept
            marker = ""
            if j == 1 and keep_strategy == "first":
                marker = " [KEEP]"

            typer.echo(f"  {j}. {file_path}{marker}")

    # Preview mode (no deletion)
    if not delete:
        typer.echo(f"\n{'='*80}")
        typer.echo("PREVIEW MODE - No files will be deleted")
        typer.echo(f"Add --delete flag to remove duplicates")
        typer.echo(f"{'='*80}\n")
        return

    # Deletion mode
    typer.echo(f"\n{'='*80}")
    typer.echo("⚠️  DELETION MODE")
    typer.echo(f"{'='*80}")
    typer.echo(f"This will delete {total_duplicates} duplicate file(s)")
    typer.echo(f"Reclaimed space: {format_size(total_wasted_space)}")
    typer.echo(f"Keep strategy: {keep_strategy}")
    typer.echo()

    # Confirm deletion
    if not interactive:
        confirm = typer.confirm("Are you sure you want to delete these files?")
        if not confirm:
            typer.echo("Deletion cancelled")
            return

    # Delete duplicates
    deleted_count = 0
    deleted_space = 0
    errors = []

    for file_hash, file_list in duplicates.items():
        # Determine which file to keep based on strategy
        if keep_strategy == "oldest":
            file_list.sort(key=lambda p: p.stat().st_mtime)
        elif keep_strategy == "newest":
            file_list.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        elif keep_strategy == "shortest":
            file_list.sort(key=lambda p: len(str(p)))

        # Keep first file, delete rest
        keep_file = file_list[0]
        delete_files = file_list[1:]

        for file_path in delete_files:
            # Interactive mode: ask for each file
            if interactive:
                typer.echo(f"\nDelete: {file_path}")
                typer.echo(f"Keep:   {keep_file}")

                if not typer.confirm("Delete this file?"):
                    continue

            # Delete file
            try:
                file_size = file_path.stat().st_size
                file_path.unlink()

                deleted_count += 1
                deleted_space += file_size

                typer.echo(f"✓ Deleted: {file_path}")

            except Exception as e:
                errors.append(f"{file_path}: {str(e)}")
                typer.echo(f"✗ Error: {file_path}: {str(e)}", err=True)

    # Summary
    typer.echo(f"\n{'='*80}")
    typer.echo("DELETION SUMMARY")
    typer.echo(f"{'='*80}")
    typer.echo(f"Files deleted: {deleted_count}")
    typer.echo(f"Space reclaimed: {format_size(deleted_space)}")

    if errors:
        typer.echo(f"Errors: {len(errors)}")

    typer.echo(f"{'='*80}\n")

    if errors:
        typer.echo("❌ Some files could not be deleted:")
        for error in errors[:10]:  # Show first 10 errors
            typer.echo(f"  {error}")

        if len(errors) > 10:
            typer.echo(f"  ... and {len(errors) - 10} more errors")


if __name__ == "__main__":
    app()
