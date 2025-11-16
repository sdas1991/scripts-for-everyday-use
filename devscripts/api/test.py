#!/usr/bin/env python3
"""
API Tester - Test API endpoints from a YAML configuration file.

This utility allows you to:
- Define API test cases in a simple YAML file
- Run multiple endpoint tests automatically
- Validate response status codes, headers, and body content
- Save responses for inspection
- Generate test reports

HOW IT WORKS:
1. Reads API test definitions from a YAML file
2. Makes HTTP requests (GET, POST, PUT, DELETE, etc.)
3. Validates responses against expected criteria
4. Reports success/failure for each test
5. Can save responses and generate detailed reports

YAML FILE FORMAT:
```yaml
base_url: https://api.example.com
headers:
  Authorization: Bearer token123
  Content-Type: application/json

tests:
  - name: Get user
    method: GET
    path: /users/1
    expect_status: 200
    expect_contains: "email"

  - name: Create user
    method: POST
    path: /users
    body:
      name: John Doe
      email: john@example.com
    expect_status: 201
```

COMMON USE CASES:
- Integration testing of REST APIs
- Quick smoke tests after deployment
- API health checks
- Regression testing
"""

import json
import yaml
import time
from pathlib import Path
from typing import Dict, Any, Optional, List
from urllib.parse import urljoin
import typer

app = typer.Typer()

# Try to import requests, provide helpful error if not available
try:
    import requests
except ImportError:
    requests = None


class APITest:
    """
    Represents a single API test case.

    Attributes:
        name: Test name/description
        method: HTTP method (GET, POST, etc.)
        path: API endpoint path
        headers: Request headers
        body: Request body (for POST, PUT, etc.)
        expect_status: Expected HTTP status code
        expect_contains: String that should be in response
        expect_json: Expected JSON structure
    """

    def __init__(self, config: Dict[str, Any]):
        self.name = config.get('name', 'Unnamed test')
        self.method = config.get('method', 'GET').upper()
        self.path = config.get('path', '/')
        self.headers = config.get('headers', {})
        self.body = config.get('body')
        self.expect_status = config.get('expect_status', 200)
        self.expect_contains = config.get('expect_contains')
        self.expect_json = config.get('expect_json')
        self.timeout = config.get('timeout', 30)

    def run(self, base_url: str, global_headers: Dict[str, str]) -> Dict[str, Any]:
        """
        Execute this API test.

        Args:
            base_url: Base URL for the API
            global_headers: Headers to apply to all requests

        Returns:
            Dictionary with test results
        """
        # Combine global and test-specific headers
        headers = {**global_headers, **self.headers}

        # Build full URL
        url = urljoin(base_url, self.path)

        # Prepare request body
        json_body = None
        data_body = None

        if self.body:
            if isinstance(self.body, dict):
                json_body = self.body  # Send as JSON
            else:
                data_body = self.body  # Send as form data

        # Make the request
        start_time = time.time()

        try:
            response = requests.request(
                method=self.method,
                url=url,
                headers=headers,
                json=json_body,
                data=data_body,
                timeout=self.timeout
            )

            elapsed = time.time() - start_time

            # Validate response
            success = True
            errors = []

            # Check status code
            if response.status_code != self.expect_status:
                success = False
                errors.append(
                    f"Expected status {self.expect_status}, got {response.status_code}"
                )

            # Check if response contains expected string
            if self.expect_contains:
                if self.expect_contains not in response.text:
                    success = False
                    errors.append(f"Response doesn't contain '{self.expect_contains}'")

            # Check JSON structure
            if self.expect_json:
                try:
                    response_json = response.json()

                    # Simple validation: check if expected keys exist
                    for key in self.expect_json:
                        if key not in response_json:
                            success = False
                            errors.append(f"Missing expected JSON key: {key}")
                        elif self.expect_json[key] != response_json.get(key):
                            success = False
                            errors.append(
                                f"JSON value mismatch for '{key}': "
                                f"expected {self.expect_json[key]}, "
                                f"got {response_json.get(key)}"
                            )
                except json.JSONDecodeError:
                    success = False
                    errors.append("Response is not valid JSON")

            return {
                'success': success,
                'status_code': response.status_code,
                'elapsed': elapsed,
                'errors': errors,
                'response': response.text[:500],  # First 500 chars
                'headers': dict(response.headers)
            }

        except requests.exceptions.Timeout:
            return {
                'success': False,
                'status_code': 0,
                'elapsed': time.time() - start_time,
                'errors': [f'Request timed out after {self.timeout}s'],
                'response': '',
                'headers': {}
            }

        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'status_code': 0,
                'elapsed': time.time() - start_time,
                'errors': [f'Request failed: {str(e)}'],
                'response': '',
                'headers': {}
            }


def load_test_config(config_file: Path) -> Dict[str, Any]:
    """
    Load API test configuration from YAML file.

    Args:
        config_file: Path to YAML configuration file

    Returns:
        Parsed configuration dictionary
    """
    with open(config_file, 'r') as f:
        return yaml.safe_load(f)


@app.command()
def main(
    config_file: Path = typer.Argument(
        ...,
        help="YAML file containing API test configuration"
    ),
    output_dir: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Directory to save response outputs"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed response information"
    ),
    fail_fast: bool = typer.Option(
        False,
        "--fail-fast",
        "-f",
        help="Stop on first failure"
    ),
    save_responses: bool = typer.Option(
        False,
        "--save-responses",
        help="Save all responses to files"
    )
):
    """
    Test API endpoints from a YAML configuration file.

    This command runs automated API tests defined in a YAML file,
    validates responses, and reports results.

    EXAMPLES:

    1. Run API tests:
       devscripts api test api-tests.yml

    2. Run with verbose output:
       devscripts api test api-tests.yml --verbose

    3. Save all responses:
       devscripts api test api-tests.yml --save-responses --output ./responses

    4. Stop on first failure:
       devscripts api test api-tests.yml --fail-fast

    YAML CONFIGURATION FORMAT:

    ```yaml
    # Base URL for all endpoints
    base_url: https://api.example.com

    # Global headers (applied to all requests)
    headers:
      Authorization: Bearer YOUR_TOKEN
      Content-Type: application/json

    # List of tests
    tests:
      - name: Get user by ID
        method: GET
        path: /users/1
        expect_status: 200
        expect_contains: "email"

      - name: Create new user
        method: POST
        path: /users
        body:
          name: John Doe
          email: john@example.com
        expect_status: 201
        expect_json:
          name: John Doe

      - name: Update user
        method: PUT
        path: /users/1
        body:
          name: Jane Doe
        expect_status: 200

      - name: Delete user
        method: DELETE
        path: /users/1
        expect_status: 204
    ```

    RESPONSE VALIDATION:
    - expect_status: HTTP status code (e.g., 200, 404)
    - expect_contains: String that must appear in response
    - expect_json: Key-value pairs that must match in JSON response

    HOW IT WORKS:
    1. Loads test configuration from YAML file
    2. Iterates through each test case
    3. Makes HTTP request with specified parameters
    4. Validates response against expectations
    5. Reports results with timing information
    """
    # Check if requests library is available
    if requests is None:
        typer.echo("❌ Error: 'requests' library not installed", err=True)
        typer.echo("Install with: pip install requests", err=True)
        raise typer.Exit(1)

    # Check if YAML library is available (should be in requirements)
    if yaml is None:
        typer.echo("❌ Error: 'pyyaml' library not installed", err=True)
        typer.echo("Install with: pip install pyyaml", err=True)
        raise typer.Exit(1)

    # Load configuration
    if not config_file.exists():
        typer.echo(f"❌ Error: Config file '{config_file}' not found", err=True)
        raise typer.Exit(1)

    try:
        config = load_test_config(config_file)
    except Exception as e:
        typer.echo(f"❌ Error loading config: {e}", err=True)
        raise typer.Exit(1)

    # Extract configuration
    base_url = config.get('base_url', '')
    global_headers = config.get('headers', {})
    test_configs = config.get('tests', [])

    if not base_url:
        typer.echo("❌ Error: 'base_url' not specified in config", err=True)
        raise typer.Exit(1)

    if not test_configs:
        typer.echo("❌ Error: No tests defined in config", err=True)
        raise typer.Exit(1)

    # Create output directory if needed
    if output_dir and save_responses:
        output_dir.mkdir(parents=True, exist_ok=True)

    # Run tests
    typer.echo(f"\n🧪 Running API Tests\n")
    typer.echo(f"{'='*80}")
    typer.echo(f"Base URL: {base_url}")
    typer.echo(f"Tests: {len(test_configs)}")
    typer.echo(f"{'='*80}\n")

    results = []
    passed = 0
    failed = 0

    for i, test_config in enumerate(test_configs, 1):
        # Create test instance
        test = APITest(test_config)

        # Display test info
        typer.echo(f"[{i}/{len(test_configs)}] {test.name}")
        typer.echo(f"  {test.method} {test.path}")

        # Run test
        result = test.run(base_url, global_headers)
        results.append({'test': test, 'result': result})

        # Display result
        if result['success']:
            passed += 1
            typer.echo(f"  ✅ PASS ({result['elapsed']:.2f}s) - Status: {result['status_code']}")
        else:
            failed += 1
            typer.echo(f"  ❌ FAIL ({result['elapsed']:.2f}s)")

            for error in result['errors']:
                typer.echo(f"     • {error}")

        # Show verbose output
        if verbose:
            typer.echo(f"  Response headers: {json.dumps(result['headers'], indent=2)}")
            typer.echo(f"  Response preview: {result['response'][:200]}...")

        # Save response if requested
        if save_responses and output_dir:
            response_file = output_dir / f"test_{i}_{test.name.replace(' ', '_')}.txt"
            with open(response_file, 'w') as f:
                f.write(f"Test: {test.name}\n")
                f.write(f"URL: {urljoin(base_url, test.path)}\n")
                f.write(f"Method: {test.method}\n")
                f.write(f"Status: {result['status_code']}\n")
                f.write(f"\nResponse:\n{result['response']}\n")

        typer.echo()

        # Stop on first failure if requested
        if fail_fast and not result['success']:
            typer.echo("⚠️  Stopping on first failure (--fail-fast)")
            break

    # Summary
    typer.echo(f"{'='*80}")
    typer.echo(f"TEST SUMMARY")
    typer.echo(f"{'='*80}")
    typer.echo(f"Total: {len(results)} | Passed: {passed} | Failed: {failed}")

    if failed == 0:
        typer.echo("✅ All tests passed!")
    else:
        typer.echo(f"❌ {failed} test(s) failed")

    typer.echo(f"{'='*80}\n")

    # Exit with error code if any tests failed
    if failed > 0:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
