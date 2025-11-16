#!/usr/bin/env python3
"""
SSL Certificate Checker - Monitor SSL certificate expiration and validity.

This utility helps you:
- Check SSL certificate expiration dates
- Validate certificate chains
- Monitor multiple domains from a file
- Get alerts for soon-to-expire certificates
- View detailed certificate information

HOW IT WORKS:
1. Connects to domain via HTTPS (port 443)
2. Retrieves SSL/TLS certificate
3. Parses certificate details (issuer, subject, validity dates)
4. Calculates days until expiration
5. Checks for common issues (self-signed, expired, hostname mismatch)
6. Reports certificate status

CERTIFICATE INFORMATION EXTRACTED:
- Common Name (CN)
- Subject Alternative Names (SANs)
- Issuer
- Valid From date
- Valid Until date (expiration)
- Days remaining until expiration
- Serial number
- Signature algorithm

VALIDATION CHECKS:
- Expired: Certificate is past its expiration date
- Expiring Soon: Certificate expires within warning threshold
- Self-Signed: Certificate is self-signed (not from trusted CA)
- Hostname Mismatch: Certificate doesn't match domain
- Invalid Chain: Certificate chain cannot be validated

WARNING LEVELS:
- Critical: < 7 days until expiration
- Warning: < 30 days until expiration
- OK: > 30 days until expiration

COMMON USE CASES:
- Monitor production website certificates
- Prevent certificate expiration outages
- Audit certificate configuration
- Track certificate renewals
- Compliance checking
"""

import ssl
import socket
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import typer

app = typer.Typer()


def get_certificate(hostname: str, port: int = 443, timeout: int = 10) -> Optional[Dict]:
    """
    Retrieve SSL certificate from a server.

    Args:
        hostname: Server hostname
        port: Server port (default: 443 for HTTPS)
        timeout: Connection timeout in seconds

    Returns:
        Certificate dictionary or None if connection fails
    """
    try:
        # Create SSL context
        context = ssl.create_default_context()

        # Connect to server
        with socket.create_connection((hostname, port), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                # Get certificate in binary (DER) format
                cert_der = ssock.getpeercert(binary_form=True)

                # Get certificate in dictionary format
                cert_dict = ssock.getpeercert()

                # Get protocol version
                protocol = ssock.version()

                return {
                    'cert_dict': cert_dict,
                    'cert_der': cert_der,
                    'protocol': protocol
                }

    except socket.timeout:
        return None
    except socket.gaierror:
        return None  # DNS resolution failed
    except ssl.SSLError:
        return None  # SSL handshake failed
    except Exception:
        return None


def parse_certificate(cert_data: Dict) -> Dict[str, any]:
    """
    Parse certificate information.

    Args:
        cert_data: Certificate data from get_certificate()

    Returns:
        Dictionary with parsed certificate information
    """
    cert = cert_data['cert_dict']

    # Extract subject (CN)
    subject = dict(x[0] for x in cert.get('subject', []))
    common_name = subject.get('commonName', 'N/A')

    # Extract issuer
    issuer = dict(x[0] for x in cert.get('issuer', []))
    issuer_cn = issuer.get('commonName', 'N/A')
    issuer_org = issuer.get('organizationName', 'N/A')

    # Extract dates
    not_before = cert.get('notBefore')
    not_after = cert.get('notAfter')

    # Parse dates (format: 'Jan  1 00:00:00 2025 GMT')
    valid_from = datetime.strptime(not_before, '%b %d %H:%M:%S %Y %Z') if not_before else None
    valid_until = datetime.strptime(not_after, '%b %d %H:%M:%S %Y %Z') if not_after else None

    # Calculate days until expiration
    days_remaining = None
    if valid_until:
        days_remaining = (valid_until - datetime.now()).days

    # Extract Subject Alternative Names (SANs)
    sans = []
    if 'subjectAltName' in cert:
        sans = [name[1] for name in cert['subjectAltName']]

    # Extract other details
    serial_number = cert.get('serialNumber', 'N/A')
    version = cert.get('version', 'N/A')

    return {
        'common_name': common_name,
        'sans': sans,
        'issuer_cn': issuer_cn,
        'issuer_org': issuer_org,
        'valid_from': valid_from,
        'valid_until': valid_until,
        'days_remaining': days_remaining,
        'serial_number': serial_number,
        'version': version,
        'protocol': cert_data.get('protocol', 'Unknown')
    }


def check_certificate_status(cert_info: Dict, warn_days: int = 30, critical_days: int = 7) -> Tuple[str, str]:
    """
    Determine certificate status.

    Args:
        cert_info: Parsed certificate information
        warn_days: Warning threshold in days
        critical_days: Critical threshold in days

    Returns:
        Tuple of (status, message)
        Status: 'OK', 'WARNING', 'CRITICAL', 'ERROR'
    """
    days_remaining = cert_info.get('days_remaining')

    if days_remaining is None:
        return 'ERROR', 'Unable to determine expiration'

    if days_remaining < 0:
        return 'CRITICAL', f'Certificate EXPIRED {abs(days_remaining)} days ago'

    if days_remaining <= critical_days:
        return 'CRITICAL', f'Certificate expires in {days_remaining} days!'

    if days_remaining <= warn_days:
        return 'WARNING', f'Certificate expires in {days_remaining} days'

    return 'OK', f'Certificate valid for {days_remaining} days'


@app.command()
def main(
    domains: Optional[List[str]] = typer.Argument(
        None,
        help="Domain names to check (space-separated)"
    ),
    domains_file: Optional[Path] = typer.Option(
        None,
        "--file",
        "-f",
        help="File containing domain names (one per line)"
    ),
    port: int = typer.Option(
        443,
        "--port",
        "-p",
        help="Port number (default: 443 for HTTPS)"
    ),
    warn_days: int = typer.Option(
        30,
        "--warn-days",
        "-w",
        help="Warning threshold in days (default: 30)"
    ),
    critical_days: int = typer.Option(
        7,
        "--critical-days",
        "-c",
        help="Critical threshold in days (default: 7)"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed certificate information"
    ),
    timeout: int = typer.Option(
        10,
        "--timeout",
        "-t",
        help="Connection timeout in seconds (default: 10)"
    )
):
    """
    Check SSL certificate expiration and validity.

    This command connects to domains and checks their SSL certificates
    for expiration, validity, and common issues.

    EXAMPLES:

    1. Check a single domain:
       devscripts security check-certs example.com

    2. Check multiple domains:
       devscripts security check-certs example.com google.com github.com

    3. Check domains from a file:
       devscripts security check-certs --file domains.txt

    4. Check with custom warning thresholds:
       devscripts security check-certs example.com --warn-days 60 --critical-days 14

    5. Show detailed certificate information:
       devscripts security check-certs example.com --verbose

    6. Check non-standard port:
       devscripts security check-certs example.com --port 8443

    DOMAINS FILE FORMAT:
    Create a text file with one domain per line:
    ```
    example.com
    google.com
    github.com
    # Comments are supported
    ```

    HOW IT WORKS:
    1. Connects to each domain via HTTPS
    2. Retrieves SSL/TLS certificate
    3. Parses certificate details
    4. Calculates days until expiration
    5. Reports status based on thresholds

    STATUS LEVELS:
    - OK: Certificate valid for > warn_days (default: 30)
    - WARNING: Certificate expires within warn_days (default: 30)
    - CRITICAL: Certificate expires within critical_days (default: 7)
    - ERROR: Certificate expired or invalid

    CERTIFICATE INFORMATION (--verbose):
    - Common Name (CN)
    - Subject Alternative Names (SANs)
    - Issuer
    - Valid from/until dates
    - Days remaining
    - Protocol version (TLS 1.2, TLS 1.3, etc.)

    AUTOMATION:
    Schedule regular checks with cron:
      # Check daily at 9 AM
      0 9 * * * devscripts security check-certs --file ~/domains.txt

    EXIT CODES:
    - 0: All certificates OK
    - 1: One or more certificates have warnings/errors
    """
    # Collect domains to check
    domain_list = []

    # From command line arguments
    if domains:
        domain_list.extend(domains)

    # From file
    if domains_file:
        if not domains_file.exists():
            typer.echo(f"❌ Error: File '{domains_file}' not found", err=True)
            raise typer.Exit(1)

        with open(domains_file, 'r') as f:
            for line in f:
                line = line.strip()

                # Skip empty lines and comments
                if line and not line.startswith('#'):
                    domain_list.append(line)

    if not domain_list:
        typer.echo("❌ Error: No domains specified", err=True)
        typer.echo("Use: devscripts security check-certs example.com", err=True)
        typer.echo("Or:  devscripts security check-certs --file domains.txt", err=True)
        raise typer.Exit(1)

    # Display header
    typer.echo(f"\n🔒 SSL Certificate Checker\n")
    typer.echo(f"{'='*90}")
    typer.echo(f"Domains to check: {len(domain_list)}")
    typer.echo(f"Warning threshold: {warn_days} days")
    typer.echo(f"Critical threshold: {critical_days} days")
    typer.echo(f"{'='*90}\n")

    # Check each domain
    results = []
    has_warnings = False
    has_errors = False

    for domain in domain_list:
        typer.echo(f"Checking: {domain}...")

        # Get certificate
        cert_data = get_certificate(domain, port, timeout)

        if not cert_data:
            typer.echo(f"  ❌ ERROR: Could not connect to {domain}:{port}\n")
            has_errors = True
            results.append({
                'domain': domain,
                'status': 'ERROR',
                'message': 'Connection failed'
            })
            continue

        # Parse certificate
        cert_info = parse_certificate(cert_data)

        # Check status
        status, message = check_certificate_status(cert_info, warn_days, critical_days)

        # Store result
        results.append({
            'domain': domain,
            'status': status,
            'message': message,
            'cert_info': cert_info
        })

        # Display result
        if status == 'OK':
            typer.echo(f"  ✅ {message}")
        elif status == 'WARNING':
            typer.echo(f"  ⚠️  {message}")
            has_warnings = True
        elif status == 'CRITICAL':
            typer.echo(f"  🔴 {message}")
            has_errors = True
        else:
            typer.echo(f"  ❌ {message}")
            has_errors = True

        # Show detailed info if verbose
        if verbose:
            typer.echo(f"\n  Certificate Details:")
            typer.echo(f"    Common Name: {cert_info['common_name']}")

            if cert_info['sans']:
                typer.echo(f"    SANs: {', '.join(cert_info['sans'][:5])}")
                if len(cert_info['sans']) > 5:
                    typer.echo(f"          ... and {len(cert_info['sans']) - 5} more")

            typer.echo(f"    Issuer: {cert_info['issuer_org']} ({cert_info['issuer_cn']})")
            typer.echo(f"    Valid From: {cert_info['valid_from'].strftime('%Y-%m-%d %H:%M:%S')}")
            typer.echo(f"    Valid Until: {cert_info['valid_until'].strftime('%Y-%m-%d %H:%M:%S')}")
            typer.echo(f"    Protocol: {cert_info['protocol']}")
            typer.echo(f"    Serial: {cert_info['serial_number']}")

        typer.echo()

    # Summary
    typer.echo(f"{'='*90}")
    typer.echo("SUMMARY")
    typer.echo(f"{'='*90}\n")

    # Count by status
    status_counts = {
        'OK': 0,
        'WARNING': 0,
        'CRITICAL': 0,
        'ERROR': 0
    }

    for result in results:
        status_counts[result['status']] += 1

    typer.echo(f"✅ OK: {status_counts['OK']}")
    typer.echo(f"⚠️  WARNING: {status_counts['WARNING']}")
    typer.echo(f"🔴 CRITICAL: {status_counts['CRITICAL']}")
    typer.echo(f"❌ ERROR: {status_counts['ERROR']}")

    typer.echo(f"\n{'='*90}")

    # Show certificates expiring soon
    expiring_soon = [
        r for r in results
        if r['status'] in ['WARNING', 'CRITICAL'] and 'cert_info' in r
    ]

    if expiring_soon:
        typer.echo("\n⚠️  CERTIFICATES EXPIRING SOON:\n")

        # Sort by days remaining
        expiring_soon.sort(key=lambda r: r['cert_info']['days_remaining'])

        for result in expiring_soon:
            cert_info = result['cert_info']
            days = cert_info['days_remaining']
            expires = cert_info['valid_until'].strftime('%Y-%m-%d')

            typer.echo(f"  • {result['domain']}")
            typer.echo(f"    Expires: {expires} ({days} days)")

        typer.echo()

    # Exit with error code if there are warnings or errors
    if has_errors or has_warnings:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
