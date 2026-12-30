
from pathlib import Path
import ast

from mcp.server import MCPServer

mcp = MCPServer("AI Project Assistant")

BASE_DIR = Path(__file__).parent.resolve()

# Folders we don't need to scan
IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".idea",
}

MAX_FILE_SIZE = 1_000_000


def safe_path(filename: str) -> Path:
    """Resolve a path and ensure it stays inside the project."""

    file_path = (BASE_DIR / filename).resolve()

    if file_path != BASE_DIR and BASE_DIR not in file_path.parents:
        raise ValueError("Access denied: outside project directory")

    return file_path


def should_ignore(path: Path) -> bool:
    """Check if a path contains an ignored directory."""

    return any(part in IGNORED_DIRS for part in path.parts)


@mcp.tool()
def read_file(filename: str) -> str:
    """Read a text file from the project directory."""

    file_path = safe_path(filename)

    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {filename}")

    if file_path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("File too large")

    return file_path.read_text(encoding="utf-8")


@mcp.tool()
def list_files(directory: str = ".") -> list[str]:
    """List files in a project directory."""

    folder = safe_path(directory)

    if not folder.is_dir():
        raise NotADirectoryError(directory)

    results = []

    for item in folder.iterdir():
        if item.name in IGNORED_DIRS:
            continue

        if item.is_file():
            results.append(item.name)

    return sorted(results)


@mcp.tool()
def search_files(query: str) -> list[str]:
    """Search project files by filename."""

    results = []

    for path in BASE_DIR.rglob("*"):
        if should_ignore(path):
            continue

        if path.is_file() and query.lower() in path.name.lower():
            results.append(str(path.relative_to(BASE_DIR)))

    return sorted(results)


@mcp.tool()
def search_in_files(keyword: str) -> dict[str, list[str]]:
    """Search for a keyword inside project text files."""

    results = {}

    for path in BASE_DIR.rglob("*"):
        if should_ignore(path) or not path.is_file():
            continue

        if path.suffix.lower() not in {
            ".py", ".txt", ".md", ".json",
            ".csv", ".html", ".css", ".js"
        }:
            continue

        if path.stat().st_size > MAX_FILE_SIZE:
            continue

        try:
            lines = path.read_text(
                encoding="utf-8"
            ).splitlines()

            matches = [
                f"Line {i}: {line.strip()}"
                for i, line in enumerate(lines, start=1)
                if keyword.lower() in line.lower()
            ]

            if matches:
                results[str(path.relative_to(BASE_DIR))] = matches

        except UnicodeDecodeError:
            continue

    return results


@mcp.tool()
def get_project_structure() -> list[str]:
    """Return a simple project folder tree."""

    results = []

    for path in BASE_DIR.rglob("*"):
        if should_ignore(path):
            continue

        relative = path.relative_to(BASE_DIR)
        depth = len(relative.parts) - 1

        prefix = "    " * depth

        if path.is_dir():
            results.append(f"{prefix}[DIR] {path.name}")
        else:
            results.append(f"{prefix}{path.name}")

    return sorted(results)


@mcp.tool()
def get_file_info(filename: str) -> dict:
    """Get file metadata such as size, extension and modified time."""

    file_path = safe_path(filename)

    if not file_path.is_file():
        raise FileNotFoundError(filename)

    stat = file_path.stat()

    return {
        "filename": file_path.name,
        "extension": file_path.suffix,
        "size_bytes": stat.st_size,
        "size_kb": round(stat.st_size / 1024, 2),
        "modified_time": stat.st_mtime,
    }


@mcp.tool()
def create_file(filename: str, content: str) -> str:
    """Create a new text file inside the project directory."""

    file_path = safe_path(filename)

    if file_path == BASE_DIR:
        raise ValueError("Filename required")

    if file_path.exists():
        raise FileExistsError("File already exists")

    if len(content.encode("utf-8")) > MAX_FILE_SIZE:
        raise ValueError("Content too large")

    if not file_path.parent.is_dir():
        raise FileNotFoundError("Parent directory does not exist")

    file_path.write_text(content, encoding="utf-8")

    return f"Created file: {filename}"


@mcp.tool()
def check_syntax(filename: str) -> dict:
    """Check Python file syntax without executing the code."""

    file_path = safe_path(filename)

    if file_path.suffix != ".py":
        raise ValueError("Only Python files supported")

    if not file_path.is_file():
        raise FileNotFoundError(filename)

    if file_path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("File too large")

    try:
        source = file_path.read_text(encoding="utf-8")
        ast.parse(source, filename=filename)

        return {
            "valid": True,
            "message": "Syntax is valid"
        }

    except SyntaxError as error:
        return {
            "valid": False,
            "error": error.msg,
            "line": error.lineno,
            "column": error.offset,
        }


if __name__ == "__main__":
    mcp.run()
