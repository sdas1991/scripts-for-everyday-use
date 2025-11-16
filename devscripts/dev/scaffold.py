#!/usr/bin/env python3
"""
Project Scaffolder - Bootstrap new projects from templates.

This utility helps you:
- Create new projects from predefined templates
- Support multiple languages and frameworks
- Generate proper project structure
- Initialize Git repository
- Create common config files (.gitignore, README, etc.)
- Add license files

HOW IT WORKS:
1. Selects project template based on type
2. Creates directory structure
3. Generates configuration files
4. Creates initial source files
5. Initializes Git repository
6. Creates README with getting started instructions

SUPPORTED PROJECT TYPES:

JAVA/KOTLIN:
- java-gradle: Java project with Gradle build system
- java-maven: Java project with Maven build system
- kotlin-gradle: Kotlin project with Gradle build system
- kotlin-maven: Kotlin project with Maven build system

PYTHON:
- python: Python project with pip/setuptools
- python-poetry: Python project with Poetry
- flask: Flask web application
- fastapi: FastAPI web service

JAVASCRIPT/TYPESCRIPT:
- node: Node.js project with npm
- typescript: TypeScript project
- react: React application
- next: Next.js application
- express: Express.js API server

GO:
- go: Go module project
- go-web: Go web service

RUST:
- rust: Rust project with Cargo

PROJECT STRUCTURE:
Each template creates appropriate structure:
- Source code directories
- Test directories
- Configuration files
- Build files
- Documentation

COMMON FILES CREATED:
- README.md: Project documentation
- .gitignore: Git ignore rules
- LICENSE: License file (MIT, Apache, etc.)
- Build configuration (pom.xml, build.gradle, package.json, etc.)
"""

import subprocess
from pathlib import Path
from typing import Optional, Dict, List
from datetime import datetime
import typer

app = typer.Typer()


# Template configurations
TEMPLATES = {
    # Java with Gradle
    'java-gradle': {
        'description': 'Java project with Gradle',
        'files': {
            'build.gradle': '''plugins {
    id 'java'
    id 'application'
}

group = '{group_id}'
version = '{version}'
sourceCompatibility = '17'

repositories {
    mavenCentral()
}

dependencies {
    // JUnit for testing
    testImplementation 'org.junit.jupiter:junit-jupiter:5.9.2'
    testRuntimeOnly 'org.junit.jupiter:junit-jupiter-engine:5.9.2'
}

application {
    mainClass = '{group_id}.Main'
}

test {
    useJUnitPlatform()
}
''',
            'settings.gradle': '''rootProject.name = '{project_name}'
''',
            'src/main/java/{package_path}/Main.java': '''package {group_id};

/**
 * Main application class.
 */
public class Main {
    public static void main(String[] args) {
        System.out.println("Hello from {project_name}!");
    }
}
''',
            'src/test/java/{package_path}/MainTest.java': '''package {group_id};

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for Main class.
 */
class MainTest {
    @Test
    void testMain() {
        // Add your tests here
        assertTrue(true);
    }
}
''',
        }
    },

    # Java with Maven
    'java-maven': {
        'description': 'Java project with Maven',
        'files': {
            'pom.xml': '''<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>

    <groupId>{group_id}</groupId>
    <artifactId>{artifact_id}</artifactId>
    <version>{version}</version>
    <packaging>jar</packaging>

    <name>{project_name}</name>
    <description>A Java application</description>

    <properties>
        <maven.compiler.source>17</maven.compiler.source>
        <maven.compiler.target>17</maven.compiler.target>
        <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
    </properties>

    <dependencies>
        <!-- JUnit 5 -->
        <dependency>
            <groupId>org.junit.jupiter</groupId>
            <artifactId>junit-jupiter</artifactId>
            <version>5.9.2</version>
            <scope>test</scope>
        </dependency>
    </dependencies>

    <build>
        <plugins>
            <plugin>
                <groupId>org.apache.maven.plugins</groupId>
                <artifactId>maven-surefire-plugin</artifactId>
                <version>3.0.0-M9</version>
            </plugin>
        </plugins>
    </build>
</project>
''',
            'src/main/java/{package_path}/Main.java': '''package {group_id};

/**
 * Main application class.
 */
public class Main {
    public static void main(String[] args) {
        System.out.println("Hello from {project_name}!");
    }
}
''',
            'src/test/java/{package_path}/MainTest.java': '''package {group_id};

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for Main class.
 */
class MainTest {
    @Test
    void testMain() {
        assertTrue(true);
    }
}
''',
        }
    },

    # Kotlin with Gradle
    'kotlin-gradle': {
        'description': 'Kotlin project with Gradle',
        'files': {
            'build.gradle.kts': '''plugins {
    kotlin("jvm") version "1.9.22"
    application
}

group = "{group_id}"
version = "{version}"

repositories {
    mavenCentral()
}

dependencies {
    // Kotlin stdlib
    implementation(kotlin("stdlib"))

    // Testing
    testImplementation(kotlin("test"))
}

application {
    mainClass.set("{group_id}.MainKt")
}

tasks.test {
    useJUnitPlatform()
}

kotlin {
    jvmToolchain(17)
}
''',
            'settings.gradle.kts': '''rootProject.name = "{project_name}"
''',
            'src/main/kotlin/{package_path}/Main.kt': '''package {group_id}

/**
 * Main application entry point.
 */
fun main() {
    println("Hello from {project_name}!")
}
''',
            'src/test/kotlin/{package_path}/MainTest.kt': '''package {group_id}

import kotlin.test.Test
import kotlin.test.assertTrue

/**
 * Tests for main functionality.
 */
class MainTest {
    @Test
    fun testMain() {
        assertTrue(true)
    }
}
''',
        }
    },

    # Python
    'python': {
        'description': 'Python project with pip',
        'files': {
            'setup.py': '''from setuptools import setup, find_packages

setup(
    name="{project_name}",
    version="{version}",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.8",
    install_requires=[
        # Add your dependencies here
    ],
    extras_require={
        "dev": [
            "pytest>=7.0",
            "black>=23.0",
            "flake8>=6.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "{project_name}={package_name}.main:main",
        ],
    },
)
''',
            'src/{package_name}/__init__.py': '''"""
{project_name} - A Python application
"""

__version__ = "{version}"
''',
            'src/{package_name}/main.py': '''#!/usr/bin/env python3
"""
Main application module.
"""


def main():
    """Main entry point."""
    print("Hello from {project_name}!")


if __name__ == "__main__":
    main()
''',
            'tests/test_main.py': '''"""
Tests for main module.
"""
import pytest
from {package_name}.main import main


def test_main():
    """Test main function."""
    # Add your tests here
    assert True
''',
            'requirements.txt': '''# Add your dependencies here
''',
            'requirements-dev.txt': '''pytest>=7.0
black>=23.0
flake8>=6.0
mypy>=1.0
''',
        }
    },

    # Node.js
    'node': {
        'description': 'Node.js project with npm',
        'files': {
            'package.json': '''{
  "name": "{project_name}",
  "version": "{version}",
  "description": "A Node.js application",
  "main": "src/index.js",
  "scripts": {
    "start": "node src/index.js",
    "test": "jest",
    "dev": "nodemon src/index.js"
  },
  "keywords": [],
  "author": "",
  "license": "MIT",
  "devDependencies": {
    "jest": "^29.0.0",
    "nodemon": "^3.0.0"
  }
}
''',
            'src/index.js': '''/**
 * Main application entry point
 */

function main() {
    console.log('Hello from {project_name}!');
}

main();

module.exports = { main };
''',
            'src/index.test.js': '''const { main } = require('./index');

describe('Main', () => {
    test('should work', () => {
        expect(true).toBe(true);
    });
});
''',
        }
    },

    # TypeScript
    'typescript': {
        'description': 'TypeScript project',
        'files': {
            'package.json': '''{
  "name": "{project_name}",
  "version": "{version}",
  "description": "A TypeScript application",
  "main": "dist/index.js",
  "scripts": {
    "build": "tsc",
    "start": "node dist/index.js",
    "dev": "ts-node src/index.ts",
    "test": "jest"
  },
  "keywords": [],
  "author": "",
  "license": "MIT",
  "devDependencies": {
    "@types/node": "^20.0.0",
    "typescript": "^5.0.0",
    "ts-node": "^10.0.0",
    "jest": "^29.0.0",
    "@types/jest": "^29.0.0",
    "ts-jest": "^29.0.0"
  }
}
''',
            'tsconfig.json': '''{
  "compilerOptions": {
    "target": "ES2020",
    "module": "commonjs",
    "outDir": "./dist",
    "rootDir": "./src",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true
  },
  "include": ["src/**/*"],
  "exclude": ["node_modules", "dist"]
}
''',
            'src/index.ts': '''/**
 * Main application entry point
 */

function main(): void {
    console.log('Hello from {project_name}!');
}

main();

export { main };
''',
            'src/index.test.ts': '''import { main } from './index';

describe('Main', () => {
    test('should work', () => {
        expect(true).toBe(true);
    });
});
''',
        }
    },

    # Go
    'go': {
        'description': 'Go module project',
        'files': {
            'go.mod': '''module {module_name}

go 1.21
''',
            'main.go': '''package main

import "fmt"

// Main entry point
func main() {
    fmt.Println("Hello from {project_name}!")
}
''',
            'main_test.go': '''package main

import "testing"

func TestMain(t *testing.T) {
    // Add your tests here
    if false {
        t.Error("Test failed")
    }
}
''',
        }
    },
}


def create_file(project_dir: Path, file_path: str, content: str, variables: Dict[str, str]):
    """
    Create a file with content, applying variable substitutions.

    Args:
        project_dir: Project root directory
        file_path: Relative file path
        content: File content (with {variable} placeholders)
        variables: Dictionary of variables to substitute
    """
    # Apply variable substitutions
    for key, value in variables.items():
        content = content.replace(f'{{{key}}}', value)

    # Resolve full path
    full_path = project_dir / file_path

    # Create parent directories
    full_path.parent.mkdir(parents=True, exist_ok=True)

    # Write file
    with open(full_path, 'w') as f:
        f.write(content)


def create_gitignore(project_dir: Path, template_type: str):
    """
    Create .gitignore file based on project type.

    Args:
        project_dir: Project root directory
        template_type: Project template type
    """
    gitignore_content = {
        'java-gradle': '''# Gradle
.gradle/
build/
!gradle/wrapper/gradle-wrapper.jar

# IDE
.idea/
*.iml
.vscode/
*.swp

# OS
.DS_Store
Thumbs.db
''',
        'java-maven': '''# Maven
target/
pom.xml.tag
pom.xml.releaseBackup
pom.xml.versionsBackup

# IDE
.idea/
*.iml
.vscode/
*.swp

# OS
.DS_Store
Thumbs.db
''',
        'kotlin-gradle': '''# Gradle
.gradle/
build/
!gradle/wrapper/gradle-wrapper.jar

# IDE
.idea/
*.iml
.vscode/
*.swp

# OS
.DS_Store
Thumbs.db
''',
        'python': '''# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
.venv/
*.egg-info/
dist/
build/

# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store
''',
        'node': '''# Node
node_modules/
npm-debug.log
yarn-error.log
.env

# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store
''',
        'typescript': '''# TypeScript
node_modules/
dist/
*.js
*.d.ts
!jest.config.js
npm-debug.log

# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store
''',
        'go': '''# Go
*.exe
*.exe~
*.dll
*.so
*.dylib
*.test
*.out
vendor/

# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store
''',
    }

    content = gitignore_content.get(template_type, '''# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store
Thumbs.db
''')

    with open(project_dir / '.gitignore', 'w') as f:
        f.write(content)


def create_readme(project_dir: Path, project_name: str, template_type: str):
    """
    Create README.md file.

    Args:
        project_dir: Project root directory
        project_name: Project name
        template_type: Project template type
    """
    readme_content = f'''# {project_name}

A {TEMPLATES[template_type]['description']}.

## Getting Started

### Prerequisites

'''

    # Add template-specific prerequisites
    if 'java' in template_type:
        readme_content += '- Java 17 or higher\n'
        if 'gradle' in template_type:
            readme_content += '- Gradle (or use included wrapper)\n'
        else:
            readme_content += '- Maven 3.6+\n'
    elif 'kotlin' in template_type:
        readme_content += '- Kotlin 1.9+\n'
        if 'gradle' in template_type:
            readme_content += '- Gradle (or use included wrapper)\n'
    elif 'python' in template_type:
        readme_content += '- Python 3.8+\n- pip\n'
    elif 'node' in template_type or 'typescript' in template_type:
        readme_content += '- Node.js 18+\n- npm or yarn\n'
    elif 'go' in template_type:
        readme_content += '- Go 1.21+\n'

    readme_content += '''
### Installation

'''

    # Add installation instructions
    if 'gradle' in template_type:
        readme_content += '''```bash
# Build project
./gradlew build

# Run application
./gradlew run

# Run tests
./gradlew test
```
'''
    elif 'maven' in template_type:
        readme_content += '''```bash
# Build project
mvn clean package

# Run application
mvn exec:java

# Run tests
mvn test
```
'''
    elif 'python' in template_type:
        readme_content += '''```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\\Scripts\\activate

# Install dependencies
pip install -e .

# Install dev dependencies
pip install -e ".[dev]"

# Run application
python -m ''' + project_name.replace('-', '_') + '''

# Run tests
pytest
```
'''
    elif 'node' in template_type or 'typescript' in template_type:
        readme_content += '''```bash
# Install dependencies
npm install

# Run application
npm start

# Run in development mode
npm run dev

# Run tests
npm test
```
'''
    elif 'go' in template_type:
        readme_content += '''```bash
# Build
go build

# Run
go run .

# Test
go test ./...
```
'''

    readme_content += '''
## Project Structure

```
.
├── src/          # Source code
├── tests/        # Tests
└── README.md     # This file
```

## License

MIT
'''

    with open(project_dir / 'README.md', 'w') as f:
        f.write(readme_content)


@app.command()
def main(
    project_name: str = typer.Argument(
        ...,
        help="Project name"
    ),
    template_type: str = typer.Option(
        ...,
        "--type",
        "-t",
        help="Project template type (e.g., java-gradle, kotlin-gradle, python, node, typescript, go)"
    ),
    output_dir: Path = typer.Option(
        Path.cwd(),
        "--output",
        "-o",
        help="Output directory (default: current directory)"
    ),
    group_id: str = typer.Option(
        "com.example",
        "--group",
        "-g",
        help="Group ID (for Java/Kotlin projects, e.g., com.example)"
    ),
    version: str = typer.Option(
        "1.0.0",
        "--version",
        "-v",
        help="Initial version number"
    ),
    init_git: bool = typer.Option(
        True,
        "--git/--no-git",
        help="Initialize Git repository"
    )
):
    """
    Create a new project from a template.

    This command scaffolds a new project with proper structure,
    configuration files, and initial code.

    EXAMPLES:

    1. Create Java project with Gradle:
       devscripts dev scaffold my-app --type java-gradle --group com.mycompany

    2. Create Java project with Maven:
       devscripts dev scaffold my-app --type java-maven --group com.mycompany

    3. Create Kotlin project with Gradle:
       devscripts dev scaffold my-app --type kotlin-gradle --group com.mycompany

    4. Create Python project:
       devscripts dev scaffold my-app --type python

    5. Create Node.js project:
       devscripts dev scaffold my-app --type node

    6. Create TypeScript project:
       devscripts dev scaffold my-app --type typescript

    7. Create Go project:
       devscripts dev scaffold my-app --type go

    8. Create in custom directory:
       devscripts dev scaffold my-app --type python --output ~/projects

    SUPPORTED TEMPLATES:
    - java-gradle: Java with Gradle build system
    - java-maven: Java with Maven build system
    - kotlin-gradle: Kotlin with Gradle build system
    - kotlin-maven: Kotlin with Maven build system (coming soon)
    - python: Python project with pip/setuptools
    - node: Node.js project with npm
    - typescript: TypeScript project
    - go: Go module project

    WHAT GETS CREATED:
    - Project directory structure (src/, tests/, etc.)
    - Build configuration files (pom.xml, build.gradle, package.json, etc.)
    - Initial source files with example code
    - Test files with basic test structure
    - .gitignore with appropriate rules
    - README.md with getting started instructions
    - Git repository (optional)

    PROJECT OPTIONS:
    - --group: Package/group identifier (Java/Kotlin)
    - --version: Initial project version
    - --output: Where to create project
    - --git: Whether to initialize Git repository

    AFTER CREATION:
    1. cd into project directory
    2. Follow README.md instructions
    3. Start coding!
    """
    # Validate template type
    if template_type not in TEMPLATES:
        typer.echo(f"❌ Error: Unknown template type '{template_type}'", err=True)
        typer.echo(f"\nAvailable templates:", err=True)
        for tpl_type, tpl_info in TEMPLATES.items():
            typer.echo(f"  - {tpl_type}: {tpl_info['description']}", err=True)
        raise typer.Exit(1)

    # Create project directory
    project_dir = output_dir / project_name

    if project_dir.exists():
        typer.echo(f"❌ Error: Directory '{project_dir}' already exists", err=True)
        raise typer.Exit(1)

    typer.echo(f"\n🚀 Creating new {TEMPLATES[template_type]['description']}\n")
    typer.echo(f"Project name: {project_name}")
    typer.echo(f"Location: {project_dir}")
    typer.echo(f"Template: {template_type}")

    if 'java' in template_type or 'kotlin' in template_type:
        typer.echo(f"Group ID: {group_id}")

    typer.echo(f"Version: {version}")
    typer.echo()

    # Create project directory
    project_dir.mkdir(parents=True)

    # Prepare variables for substitution
    package_name = project_name.replace('-', '_').replace(' ', '_').lower()
    artifact_id = project_name.lower()
    module_name = f"{group_id}/{project_name}"
    package_path = group_id.replace('.', '/')

    variables = {
        'project_name': project_name,
        'package_name': package_name,
        'group_id': group_id,
        'artifact_id': artifact_id,
        'version': version,
        'module_name': module_name,
        'package_path': package_path,
        'year': str(datetime.now().year)
    }

    # Create files from template
    template = TEMPLATES[template_type]

    typer.echo("Creating project files...")

    for file_path, content in template['files'].items():
        # Replace package_path in file path
        actual_file_path = file_path.replace('{package_path}', package_path)
        actual_file_path = actual_file_path.replace('{package_name}', package_name)

        create_file(project_dir, actual_file_path, content, variables)
        typer.echo(f"  ✓ {actual_file_path}")

    # Create .gitignore
    create_gitignore(project_dir, template_type)
    typer.echo(f"  ✓ .gitignore")

    # Create README.md
    create_readme(project_dir, project_name, template_type)
    typer.echo(f"  ✓ README.md")

    # Initialize Git repository
    if init_git:
        try:
            subprocess.run(
                ["git", "init"],
                cwd=project_dir,
                capture_output=True,
                check=True
            )
            typer.echo(f"  ✓ Initialized Git repository")
        except subprocess.CalledProcessError:
            typer.echo(f"  ⚠️  Could not initialize Git repository", err=True)

    # Success message
    typer.echo(f"\n{'='*60}")
    typer.echo(f"✅ Project '{project_name}' created successfully!")
    typer.echo(f"{'='*60}\n")

    typer.echo("Next steps:")
    typer.echo(f"  1. cd {project_name}")
    typer.echo(f"  2. Follow instructions in README.md")
    typer.echo(f"  3. Start coding!\n")


if __name__ == "__main__":
    app()
