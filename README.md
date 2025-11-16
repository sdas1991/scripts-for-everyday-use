# 🚀 DevScripts - Developer Automation Scripts

A modular collection of handy scripts and developer utilities to automate everyday development tasks. Built with Python and shell scripts using a hybrid approach for maximum flexibility and ease of use.

## 📋 Table of Contents

- [Features](#-features)
- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [Usage](#-usage)
- [Available Commands](#-available-commands)
- [Docker Usage](#-docker-usage)
- [Examples](#-examples)
- [Contributing](#-contributing)

## ✨ Features

### 🔧 Git Automation
- **Clone Multiple Repos** - Clone multiple repositories from a list or file
- **Pull All** - Pull latest changes in all repos (ideal for monorepos)
- **Status All** - Show status of all repos with uncommitted changes
- **Sync Fork** - Automatically sync a forked repo with upstream
- **Create Branch** - Create and push feature branches with naming conventions

### 🐳 Docker Utilities
- **Cleanup** - Stop and remove all containers, networks, and volumes
- **Rebuild All** - Rebuild all Dockerfiles in a repo (microservice architecture)
- **Follow Logs** - Follow logs from multiple containers simultaneously

### ☸️ Kubernetes Tools
- **Restart Deployments** - Restart all deployments in a namespace
- **Pod Logs** - Fetch logs from all pods matching a label
- **Cleanup Pods** - Clean up failed or evicted pods

### 🔐 Environment Setup
- **Generate SSH Keys** - Quickly generate SSH keys for GitHub, GitLab, etc.
- **Bootstrap Dev** - Bootstrap new developer environment with essential tools
- **AWS SSO Login** - Login via AWS SSO and cache credentials

### 💼 Productivity
- **Cleanup Projects** - Clean node_modules, build folders, caches
- **Backup Configs** - Auto-backup dotfiles and configs to tarball or Git repo
- **Focus Timer** - Pomodoro timer for focused work sessions
- **Resource Monitor** - Quick system resource view (CPU, memory, processes)

### 🤖 AI-Powered Analysis
- **Extract Errors** - Parse and summarize stack traces from logs
- **Git Summary** - Summarize recent commits in natural language

### 🌐 Network Utilities
- **Show Ports** - Display which processes are using which ports

### 🔌 API Development Tools
- **API Tester** - Test API endpoints from YAML configuration files

### 📚 Documentation Automation
- **Changelog Generator** - Auto-generate CHANGELOG.md from Git commits

### 🗄️ Database Utilities
- **Database Backup** - Automated database backups with compression and rotation (PostgreSQL, MySQL, MongoDB, SQLite)

### 📁 File Management
- **Deduplicate** - Find and remove duplicate files to reclaim disk space

### 🔒 Security Tools
- **SSL Cert Checker** - Monitor SSL certificate expiration and validity

### 🛠️ Development Workflow
- **Project Scaffolder** - Bootstrap new projects from templates (Java, Kotlin, Python, Node.js, TypeScript, Go)

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Git
- (Optional) Docker for containerized usage
- (Optional) kubectl for Kubernetes utilities

### Installation

#### Option 1: Direct Python Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/scripts-for-everyday-use.git
cd scripts-for-everyday-use

# Install dependencies
pip install -r requirements.txt

# Run directly with Python
python3 run.py --help

# Or install as a package
pip install -e .

# Now use the devscripts command
devscripts --help
```

#### Option 2: Add to PATH (Shell Wrapper)

```bash
# Clone the repository
git clone https://github.com/yourusername/scripts-for-everyday-use.git
cd scripts-for-everyday-use

# Install dependencies
pip install -r requirements.txt

# Add bin directory to your PATH
echo 'export PATH="$PATH:/path/to/scripts-for-everyday-use/bin"' >> ~/.bashrc
source ~/.bashrc

# Now use devscripts from anywhere
devscripts --help
```

#### Option 3: Docker (Recommended for Isolated Environment)

```bash
# Build the Docker image
docker build -t devscripts:latest .

# Run with Docker
docker run --rm devscripts:latest --help

# Or use docker-compose for persistent setup
docker-compose run devscripts --help
```

## 📖 Usage

The CLI follows a hierarchical structure:

```
devscripts <category> <command> [options]
```

### Categories:
- `git` - Git repository automation
- `docker` - Docker container management
- `k8s` - Kubernetes utilities
- `env` - Environment setup
- `productivity` - Productivity tools
- `ai` - AI-powered analysis
- `net` - Network utilities
- `api` - API development tools
- `docs` - Documentation automation
- `db` - Database utilities
- `files` - File management
- `security` - Security tools
- `dev` - Development workflow

## 📚 Available Commands

### Git Commands

```bash
# Clone multiple repositories
devscripts git clone-multiple --file repos.txt
devscripts git clone-multiple git@github.com:org/repo1.git git@github.com:org/repo2.git

# Pull all repositories in a directory
devscripts git pull-all ~/projects
devscripts git pull-all ~/projects --recursive

# Show status of all repositories
devscripts git status-all ~/projects
devscripts git status-all ~/projects --hide-clean

# Sync fork with upstream
devscripts git sync-fork --upstream git@github.com:original/repo.git --push

# Create and push feature branch
devscripts git create-branch "add-user-auth" --type feature
devscripts git create-branch "fix-bug" --type bugfix --user-prefix
```

### Docker Commands

```bash
# Clean up Docker environment
devscripts docker cleanup
devscripts docker cleanup --images --force

# Rebuild all Dockerfiles
devscripts docker rebuild-all
devscripts docker rebuild-all --no-cache --prefix myapp-

# Follow logs from multiple containers
devscripts docker follow-logs
devscripts docker follow-logs api --since 10m
```

### Kubernetes Commands

```bash
# Restart deployments in namespace
devscripts k8s restart-deployments production
devscripts k8s restart-deployments staging --deployment api-service

# Get logs from pods with label
devscripts k8s pod-logs "app=api" -n production
devscripts k8s pod-logs "app=worker" --follow --since 1h

# Clean up failed/evicted pods
devscripts k8s cleanup-pods
devscripts k8s cleanup-pods --namespace all --succeeded
```

### Environment Commands

```bash
# Generate SSH key
devscripts env generate-ssh-key your@email.com --service github
devscripts env generate-ssh-key your@email.com --type rsa --bits 4096

# Bootstrap development environment
devscripts env bootstrap-dev
devscripts env bootstrap-dev --git-name "John Doe" --git-email "john@example.com"

# AWS SSO login
devscripts env aws-sso-login my-dev-profile
devscripts env aws-sso-login production --no-verify
```

### Productivity Commands

```bash
# Clean up project directories
devscripts productivity cleanup-projects ~/projects
devscripts productivity cleanup-projects --dry-run

# Backup configuration files
devscripts productivity backup-configs
devscripts productivity backup-configs --type git --git-repo ~/dotfiles

# Pomodoro focus timer
devscripts productivity focus-timer
devscripts productivity focus-timer --work 50 --short-break 10 --rounds 2

# Monitor system resources
devscripts productivity resource-monitor
devscripts productivity resource-monitor --interval 5 --iterations 10
```

### AI Commands

```bash
# Extract errors from logs
devscripts ai extract-errors /var/log/app.log
devscripts ai extract-errors app.log --output errors_summary.txt --top 20

# Summarize Git commits
devscripts ai git-summary
devscripts ai git-summary --since 30d --author "John Doe"
devscripts ai git-summary --output summary.txt
```

### Network Commands

```bash
# Show which processes are using which ports
devscripts net show-ports

# Check specific port
devscripts net show-ports --port 8080

# Filter by process name
devscripts net show-ports --process nginx

# Show only listening ports
devscripts net show-ports --listening

# Show only TCP ports
devscripts net show-ports --tcp --sort port
```

### API Commands

```bash
# Test API endpoints from YAML file
devscripts api test api-tests.yml

# Run with verbose output
devscripts api test api-tests.yml --verbose

# Save responses to files
devscripts api test api-tests.yml --save-responses --output ./responses

# Stop on first failure
devscripts api test api-tests.yml --fail-fast
```

**Example YAML config (`api-tests.yml`):**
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

### Documentation Commands

```bash
# Generate changelog from last tag
devscripts docs changelog

# Generate for specific version
devscripts docs changelog --version 1.2.0

# Generate since specific tag
devscripts docs changelog --since v1.0.0 --version 1.1.0

# Save to custom file
devscripts docs changelog --output RELEASE_NOTES.md

# Don't prepend to existing file
devscripts docs changelog --no-prepend
```

### Database Commands

```bash
# Backup PostgreSQL database
devscripts db backup postgresql://user:pass@localhost/mydb

# Backup MySQL database
devscripts db backup mysql://root:password@localhost/myapp

# Backup MongoDB database
devscripts db backup mongodb://user:pass@localhost:27017/mydb

# Backup SQLite database
devscripts db backup /path/to/database.db

# Custom output directory and retention
devscripts db backup postgresql://localhost/mydb --output ~/backups --keep-days 30

# Disable automatic rotation
devscripts db backup mysql://localhost/mydb --keep-days 0
```

### File Management Commands

```bash
# Find duplicates in current directory
devscripts files deduplicate

# Find duplicates in specific directory
devscripts files deduplicate ~/Downloads

# Preview duplicates (dry run)
devscripts files deduplicate ~/Downloads

# Delete duplicates (keeps one copy)
devscripts files deduplicate ~/Downloads --delete

# Only check specific file types
devscripts files deduplicate ~/Pictures --extensions .jpg,.jpeg,.png

# Use SHA256 for more secure hashing
devscripts files deduplicate ~/Documents --algorithm sha256

# Keep oldest file from each duplicate group
devscripts files deduplicate ~/Downloads --delete --keep oldest

# Interactive deletion (choose which to delete)
devscripts files deduplicate ~/Downloads --delete --interactive
```

### Security Commands

```bash
# Check SSL certificate for a single domain
devscripts security check-certs example.com

# Check multiple domains
devscripts security check-certs example.com google.com github.com

# Check domains from a file
devscripts security check-certs --file domains.txt

# Custom warning thresholds
devscripts security check-certs example.com --warn-days 60 --critical-days 14

# Show detailed certificate information
devscripts security check-certs example.com --verbose

# Check non-standard port
devscripts security check-certs example.com --port 8443
```

**Example domains file (`domains.txt`):**
```
example.com
google.com
github.com
# Comments are supported
```

### Development Commands

```bash
# Create Java project with Gradle
devscripts dev scaffold my-app --type java-gradle --group com.mycompany

# Create Java project with Maven
devscripts dev scaffold my-app --type java-maven --group com.mycompany

# Create Kotlin project with Gradle
devscripts dev scaffold my-app --type kotlin-gradle --group com.mycompany

# Create Python project
devscripts dev scaffold my-app --type python

# Create Node.js project
devscripts dev scaffold my-app --type node

# Create TypeScript project
devscripts dev scaffold my-app --type typescript

# Create Go project
devscripts dev scaffold my-app --type go

# Create in custom directory
devscripts dev scaffold my-app --type python --output ~/projects

# Without Git initialization
devscripts dev scaffold my-app --type python --no-git
```

**Supported Project Templates:**
- `java-gradle`: Java with Gradle build system
- `java-maven`: Java with Maven build system
- `kotlin-gradle`: Kotlin with Gradle build system
- `python`: Python project with pip/setuptools
- `node`: Node.js project with npm
- `typescript`: TypeScript project
- `go`: Go module project

## 🐳 Docker Usage

### Building the Image

```bash
docker build -t devscripts:latest .
```

### Running with Docker

```bash
# Basic usage
docker run --rm devscripts:latest --help

# Mount your projects directory
docker run --rm -v ~/projects:/workspace devscripts:latest git status-all /workspace

# Mount Git config and SSH keys for Git operations
docker run --rm \
  -v ~/.gitconfig:/root/.gitconfig:ro \
  -v ~/.ssh:/root/.ssh:ro \
  -v ~/projects:/workspace \
  devscripts:latest git pull-all /workspace

# Use Docker socket for Docker commands
docker run --rm \
  -v /var/run/docker.sock:/var/run/docker.sock \
  devscripts:latest docker cleanup --force
```

### Using Docker Compose

```bash
# Start interactive shell
docker-compose run --rm devscripts bash

# Run specific commands
docker-compose run --rm devscripts git status-all /workspace
docker-compose run --rm devscripts productivity cleanup-projects /workspace
```

The docker-compose.yml automatically mounts:
- Your projects directory (`~/projects`)
- Git configuration
- SSH keys
- AWS credentials
- Docker socket
- Kubernetes config

## 💡 Examples

### Daily Developer Workflow

```bash
# Morning: Pull all your projects
devscripts git pull-all ~/projects --recursive

# Check status of all repos
devscripts git status-all ~/projects --hide-clean

# Create a new feature branch
devscripts git create-branch "implement-auth" --type feature --push

# Focus work session
devscripts productivity focus-timer --work 50 --short-break 10

# Check system resources while working
devscripts productivity resource-monitor --interval 5
```

### Weekly Cleanup

```bash
# Clean up Docker environment
devscripts docker cleanup --force

# Clean up project directories
devscripts productivity cleanup-projects ~/projects

# Backup your configs
devscripts productivity backup-configs --type git --git-repo ~/dotfiles
```

### Deployment & DevOps

```bash
# Rebuild all microservices
devscripts docker rebuild-all ~/microservices --prefix prod-

# Restart Kubernetes deployments
devscripts k8s restart-deployments production

# Check pod logs
devscripts k8s pod-logs "app=api" -n production --follow

# Clean up failed pods
devscripts k8s cleanup-pods --namespace all
```

### Log Analysis & Debugging

```bash
# Extract errors from application logs
devscripts ai extract-errors /var/log/app.log --output error_summary.txt

# Analyze Docker logs
docker logs my-container > container.log
devscripts ai extract-errors container.log --top 20

# Summarize recent Git activity
devscripts ai git-summary --since 7d --output weekly_summary.txt
```

## 🔧 Configuration

### Shell Wrapper

Add the bin directory to your PATH for easier access:

```bash
# Add to ~/.bashrc or ~/.zshrc
export PATH="$PATH:/path/to/scripts-for-everyday-use/bin"

# Create an alias
alias ds='devscripts'

# Now you can use:
ds git pull-all ~/projects
```

### Create repos.txt for Clone Multiple

```txt
# repos.txt - List of repositories to clone
git@github.com:organization/project-a.git
git@github.com:organization/project-b.git
git@github.com:organization/project-c.git

# Comments are supported
# https URLs also work
https://github.com/organization/project-d.git
```

## 🛠️ Development

### Project Structure

```
scripts-for-everyday-use/
├── devscripts/              # Python package
│   ├── __init__.py
│   ├── git/                 # Git automation modules
│   ├── docker/              # Docker utilities
│   ├── kubernetes/          # Kubernetes tools
│   ├── env/                 # Environment setup
│   ├── productivity/        # Productivity tools
│   └── ai/                  # AI-powered analysis
├── bin/                     # Shell wrapper scripts
│   └── devscripts           # Main wrapper
├── run.py                   # CLI entrypoint
├── requirements.txt         # Python dependencies
├── setup.py                 # Package setup
├── Dockerfile              # Container image
├── docker-compose.yml      # Docker Compose config
└── README.md               # This file
```

### Adding New Scripts

1. Create a new Python module in the appropriate category directory
2. Use typer for CLI functionality
3. Add the command to `run.py`
4. Update this README

Example:

```python
# devscripts/git/my_new_tool.py
import typer
app = typer.Typer()

@app.command()
def main(arg: str):
    """My new Git tool."""
    typer.echo(f"Processing: {arg}")

if __name__ == "__main__":
    app()
```

Then add to `run.py`:

```python
from devscripts.git import my_new_tool
git_app.command("my-new-tool")(my_new_tool.main)
```

## 📝 License

MIT License - feel free to use and modify for your needs.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📮 Support

For issues, questions, or suggestions, please open an issue on GitHub.

---

**Made with ❤️ for developers who automate everything**
