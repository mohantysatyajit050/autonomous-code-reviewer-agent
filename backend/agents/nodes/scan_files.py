import os

# Folders we never want to scan into
SKIP_DIRS = {".venv", "node_modules", ".git", "__pycache__", "dist", "build"}

# Extensions this node currently supports
SUPPORTED_EXTENSIONS = {".py", ".js", ".ts", ".java"}


def scan_files_node(repo_path: str) -> list[dict]:
    """
    Discover reviewable source files in a local repo path.

    Args:
        repo_path: Path to an already-cloned local repository.

    Returns:
        A list of dicts, one per matching file:
        [{"path": str, "extension": str, "size_kb": float}, ...]
        Returns an empty list if no matching files are found.

    Raises:
        FileNotFoundError: if repo_path doesn't exist.
        NotADirectoryError: if repo_path isn't a directory.
    """
    if not os.path.exists(repo_path):
        raise FileNotFoundError(f"Repo path does not exist: {repo_path}")
    if not os.path.isdir(repo_path):
        raise NotADirectoryError(f"Repo path is not a directory: {repo_path}")

    discovered_files = []

    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

        for filename in files:
            _, ext = os.path.splitext(filename)
            if ext not in SUPPORTED_EXTENSIONS:
                continue

            full_path = os.path.join(root, filename)

            try:
                size_bytes = os.path.getsize(full_path)
            except OSError:
                continue

            discovered_files.append({
                "path": full_path,
                "extension": ext,
                "size_kb": round(size_bytes / 1024, 2),
            })

    return discovered_files