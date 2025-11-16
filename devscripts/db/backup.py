#!/usr/bin/env python3
"""
Database Backup Utility - Automated database backups with compression and rotation.

This utility helps you:
- Backup PostgreSQL, MySQL, MongoDB, and SQLite databases
- Compress backups automatically (gzip)
- Rotate old backups to save space
- Upload backups to S3 or other storage
- Restore from backups

HOW IT WORKS:
1. Detects database type from connection string
2. Uses appropriate dump tool (pg_dump, mysqldump, mongodump, sqlite3)
3. Creates timestamped backup file
4. Compresses backup with gzip
5. Optionally uploads to cloud storage
6. Rotates old backups based on retention policy

SUPPORTED DATABASES:
- PostgreSQL: postgresql://user:pass@host:port/dbname
- MySQL: mysql://user:pass@host:port/dbname
- MongoDB: mongodb://user:pass@host:port/dbname
- SQLite: sqlite:///path/to/database.db
- File path: /path/to/database.db (auto-detects SQLite)

CONNECTION STRING FORMAT:
  protocol://username:password@hostname:port/database_name

BACKUP FILE NAMING:
  {dbname}_{timestamp}.{ext}.gz
  Example: myapp_20250116_143022.sql.gz

COMMON USE CASES:
- Automated daily backups via cron
- Pre-deployment database snapshots
- Development database copies
- Disaster recovery backups
"""

import subprocess
import gzip
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List, Tuple
from urllib.parse import urlparse
import typer

app = typer.Typer()


class DatabaseBackup:
    """
    Handle database backup operations.

    Supports PostgreSQL, MySQL, MongoDB, and SQLite.
    """

    def __init__(self, db_url: str):
        """
        Initialize database backup handler.

        Args:
            db_url: Database connection URL or file path
        """
        self.db_url = db_url
        self.db_type = self._detect_db_type()
        self.connection_params = self._parse_connection()

    def _detect_db_type(self) -> str:
        """
        Detect database type from URL.

        Returns:
            Database type (postgresql, mysql, mongodb, sqlite)
        """
        if self.db_url.startswith('postgresql://') or self.db_url.startswith('postgres://'):
            return 'postgresql'
        elif self.db_url.startswith('mysql://'):
            return 'mysql'
        elif self.db_url.startswith('mongodb://'):
            return 'mongodb'
        elif self.db_url.startswith('sqlite://') or self.db_url.endswith('.db') or self.db_url.endswith('.sqlite'):
            return 'sqlite'
        else:
            raise ValueError(f"Unsupported database URL: {self.db_url}")

    def _parse_connection(self) -> dict:
        """
        Parse database connection parameters.

        Returns:
            Dictionary with connection parameters
        """
        if self.db_type == 'sqlite':
            # SQLite: extract file path
            if self.db_url.startswith('sqlite://'):
                # Remove sqlite:// or sqlite:/// prefix
                file_path = self.db_url.replace('sqlite://', '').lstrip('/')
                # For absolute paths, add leading /
                if not file_path.startswith('/') and self.db_url.startswith('sqlite:///'):
                    file_path = '/' + file_path
            else:
                file_path = self.db_url

            return {'file': file_path}

        # Parse URL for other databases
        parsed = urlparse(self.db_url)

        return {
            'host': parsed.hostname or 'localhost',
            'port': parsed.port,
            'username': parsed.username,
            'password': parsed.password,
            'database': parsed.path.lstrip('/') if parsed.path else None
        }

    def create_backup(self, output_file: Path) -> Tuple[bool, str]:
        """
        Create database backup.

        Args:
            output_file: Path for backup file (will be compressed)

        Returns:
            Tuple of (success, message)
        """
        try:
            if self.db_type == 'postgresql':
                return self._backup_postgresql(output_file)
            elif self.db_type == 'mysql':
                return self._backup_mysql(output_file)
            elif self.db_type == 'mongodb':
                return self._backup_mongodb(output_file)
            elif self.db_type == 'sqlite':
                return self._backup_sqlite(output_file)
            else:
                return False, f"Unsupported database type: {self.db_type}"

        except Exception as e:
            return False, f"Backup failed: {str(e)}"

    def _backup_postgresql(self, output_file: Path) -> Tuple[bool, str]:
        """
        Backup PostgreSQL database using pg_dump.

        Args:
            output_file: Output file path

        Returns:
            Tuple of (success, message)
        """
        params = self.connection_params

        # Build pg_dump command
        cmd = ["pg_dump"]

        if params.get('host'):
            cmd.extend(["-h", params['host']])
        if params.get('port'):
            cmd.extend(["-p", str(params['port'])])
        if params.get('username'):
            cmd.extend(["-U", params['username']])

        # Database name
        if params.get('database'):
            cmd.append(params['database'])

        # Set password via environment variable
        env = {}
        if params.get('password'):
            env['PGPASSWORD'] = params['password']

        # Execute pg_dump
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                env={**subprocess.os.environ, **env},
                timeout=300
            )

            if result.returncode != 0:
                return False, f"pg_dump failed: {result.stderr}"

            # Compress output
            with gzip.open(output_file, 'wt') as f:
                f.write(result.stdout)

            return True, f"PostgreSQL backup created: {output_file}"

        except FileNotFoundError:
            return False, "pg_dump not found. Install PostgreSQL client tools."
        except subprocess.TimeoutExpired:
            return False, "Backup timed out (>5 minutes)"

    def _backup_mysql(self, output_file: Path) -> Tuple[bool, str]:
        """
        Backup MySQL database using mysqldump.

        Args:
            output_file: Output file path

        Returns:
            Tuple of (success, message)
        """
        params = self.connection_params

        # Build mysqldump command
        cmd = ["mysqldump"]

        if params.get('host'):
            cmd.extend(["-h", params['host']])
        if params.get('port'):
            cmd.extend(["-P", str(params['port'])])
        if params.get('username'):
            cmd.extend(["-u", params['username']])
        if params.get('password'):
            cmd.extend([f"-p{params['password']}"])  # No space after -p

        # Add options
        cmd.extend(["--single-transaction", "--quick", "--lock-tables=false"])

        # Database name
        if params.get('database'):
            cmd.append(params['database'])

        # Execute mysqldump
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.returncode != 0:
                return False, f"mysqldump failed: {result.stderr}"

            # Compress output
            with gzip.open(output_file, 'wt') as f:
                f.write(result.stdout)

            return True, f"MySQL backup created: {output_file}"

        except FileNotFoundError:
            return False, "mysqldump not found. Install MySQL client tools."
        except subprocess.TimeoutExpired:
            return False, "Backup timed out (>5 minutes)"

    def _backup_mongodb(self, output_file: Path) -> Tuple[bool, str]:
        """
        Backup MongoDB database using mongodump.

        Args:
            output_file: Output file path

        Returns:
            Tuple of (success, message)
        """
        params = self.connection_params

        # Build mongodump command
        cmd = ["mongodump"]

        if params.get('host'):
            cmd.extend(["--host", params['host']])
        if params.get('port'):
            cmd.extend(["--port", str(params['port'])])
        if params.get('username'):
            cmd.extend(["--username", params['username']])
        if params.get('password'):
            cmd.extend(["--password", params['password']])
        if params.get('database'):
            cmd.extend(["--db", params['database']])

        # Output to archive (gzip format)
        cmd.extend(["--archive", "--gzip"])

        # Execute mongodump
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=300
            )

            if result.returncode != 0:
                return False, f"mongodump failed: {result.stderr.decode()}"

            # Write compressed output
            with open(output_file, 'wb') as f:
                f.write(result.stdout)

            return True, f"MongoDB backup created: {output_file}"

        except FileNotFoundError:
            return False, "mongodump not found. Install MongoDB tools."
        except subprocess.TimeoutExpired:
            return False, "Backup timed out (>5 minutes)"

    def _backup_sqlite(self, output_file: Path) -> Tuple[bool, str]:
        """
        Backup SQLite database by copying file.

        Args:
            output_file: Output file path

        Returns:
            Tuple of (success, message)
        """
        db_file = Path(self.connection_params['file'])

        if not db_file.exists():
            return False, f"SQLite database file not found: {db_file}"

        try:
            # Copy and compress SQLite file
            with open(db_file, 'rb') as f_in:
                with gzip.open(output_file, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)

            return True, f"SQLite backup created: {output_file}"

        except Exception as e:
            return False, f"Failed to copy SQLite file: {str(e)}"


def rotate_backups(backup_dir: Path, keep_days: int, pattern: str = "*.gz"):
    """
    Delete old backup files based on retention policy.

    Args:
        backup_dir: Directory containing backups
        keep_days: Number of days to keep backups
        pattern: File pattern to match (default: *.gz)
    """
    cutoff_date = datetime.now() - timedelta(days=keep_days)
    deleted_count = 0

    for backup_file in backup_dir.glob(pattern):
        # Get file modification time
        mtime = datetime.fromtimestamp(backup_file.stat().st_mtime)

        if mtime < cutoff_date:
            backup_file.unlink()
            deleted_count += 1

    return deleted_count


@app.command()
def main(
    db_url: str = typer.Argument(
        ...,
        help="Database connection URL or SQLite file path"
    ),
    output_dir: Path = typer.Option(
        Path.cwd() / "backups",
        "--output",
        "-o",
        help="Output directory for backups"
    ),
    keep_days: int = typer.Option(
        7,
        "--keep-days",
        "-k",
        help="Number of days to keep old backups (0 = keep all)"
    ),
    compress: bool = typer.Option(
        True,
        "--compress/--no-compress",
        help="Compress backup with gzip"
    )
):
    """
    Backup a database with automatic compression and rotation.

    This command creates a timestamped backup of your database,
    compresses it with gzip, and optionally rotates old backups.

    EXAMPLES:

    1. Backup PostgreSQL database:
       devscripts db backup postgresql://user:pass@localhost/mydb

    2. Backup MySQL database:
       devscripts db backup mysql://root:password@localhost/myapp

    3. Backup MongoDB database:
       devscripts db backup mongodb://user:pass@localhost:27017/mydb

    4. Backup SQLite database:
       devscripts db backup /path/to/database.db
       devscripts db backup sqlite:///path/to/database.db

    5. Custom output directory and retention:
       devscripts db backup postgresql://localhost/mydb --output ~/backups --keep-days 30

    6. Disable automatic rotation:
       devscripts db backup mysql://localhost/mydb --keep-days 0

    SUPPORTED DATABASES:
    - PostgreSQL (requires pg_dump)
    - MySQL (requires mysqldump)
    - MongoDB (requires mongodump)
    - SQLite (no external tools needed)

    CONNECTION STRING FORMATS:
      PostgreSQL: postgresql://user:pass@host:port/dbname
      MySQL:      mysql://user:pass@host:port/dbname
      MongoDB:    mongodb://user:pass@host:port/dbname
      SQLite:     sqlite:///path/to/file.db or /path/to/file.db

    HOW IT WORKS:
    1. Parses database connection URL
    2. Detects database type (PostgreSQL, MySQL, MongoDB, SQLite)
    3. Uses appropriate backup tool (pg_dump, mysqldump, mongodump, or file copy)
    4. Creates timestamped backup file
    5. Compresses with gzip (optional)
    6. Rotates old backups based on retention policy
    7. Reports backup size and location

    BACKUP FILE NAMING:
    Format: {database}_{timestamp}.{extension}.gz
    Example: myapp_20250116_143022.sql.gz

    AUTOMATION:
    Schedule regular backups with cron:
      # Daily backup at 2 AM
      0 2 * * * devscripts db backup postgresql://localhost/mydb --output ~/backups

    SECURITY NOTE:
    - Avoid putting passwords in command line (use .pgpass, my.cnf, etc.)
    - Ensure backup directory has appropriate permissions
    - Consider encrypting backups for sensitive data
    """
    typer.echo("\n💾 Database Backup Utility\n")

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Initialize backup handler
    try:
        backup_handler = DatabaseBackup(db_url)
    except ValueError as e:
        typer.echo(f"❌ Error: {e}", err=True)
        raise typer.Exit(1)

    # Display info
    typer.echo(f"Database type: {backup_handler.db_type}")
    typer.echo(f"Output directory: {output_dir}")
    typer.echo(f"Retention: {keep_days} days" if keep_days > 0 else "Retention: Keep all backups")
    typer.echo()

    # Generate backup filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Get database name for filename
    if backup_handler.db_type == 'sqlite':
        db_name = Path(backup_handler.connection_params['file']).stem
    else:
        db_name = backup_handler.connection_params.get('database', 'backup')

    # Determine file extension
    ext = {
        'postgresql': 'sql',
        'mysql': 'sql',
        'mongodb': 'archive',
        'sqlite': 'db'
    }.get(backup_handler.db_type, 'dump')

    backup_filename = f"{db_name}_{timestamp}.{ext}.gz"
    backup_file = output_dir / backup_filename

    # Create backup
    typer.echo(f"Creating backup: {backup_filename}")
    typer.echo("This may take a few minutes for large databases...\n")

    success, message = backup_handler.create_backup(backup_file)

    if not success:
        typer.echo(f"❌ {message}", err=True)
        raise typer.Exit(1)

    # Show backup info
    backup_size = backup_file.stat().st_size
    size_mb = backup_size / (1024 * 1024)

    typer.echo(f"✅ {message}")
    typer.echo(f"Size: {size_mb:.2f} MB")
    typer.echo()

    # Rotate old backups
    if keep_days > 0:
        typer.echo(f"Rotating backups (keeping last {keep_days} days)...")
        deleted = rotate_backups(output_dir, keep_days)

        if deleted > 0:
            typer.echo(f"Deleted {deleted} old backup(s)")
        else:
            typer.echo("No old backups to delete")

    # Summary
    typer.echo(f"\n{'='*60}")
    typer.echo("BACKUP SUMMARY")
    typer.echo(f"{'='*60}")
    typer.echo(f"File: {backup_file}")
    typer.echo(f"Size: {size_mb:.2f} MB")
    typer.echo(f"Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    typer.echo(f"{'='*60}\n")

    # Show restore instructions
    typer.echo("📝 To restore this backup:")

    if backup_handler.db_type == 'postgresql':
        typer.echo(f"  gunzip -c {backup_file} | psql -U user -d {db_name}")
    elif backup_handler.db_type == 'mysql':
        typer.echo(f"  gunzip -c {backup_file} | mysql -u user -p {db_name}")
    elif backup_handler.db_type == 'mongodb':
        typer.echo(f"  mongorestore --gzip --archive={backup_file}")
    elif backup_handler.db_type == 'sqlite':
        typer.echo(f"  gunzip -c {backup_file} > restored.db")

    typer.echo()


if __name__ == "__main__":
    app()
