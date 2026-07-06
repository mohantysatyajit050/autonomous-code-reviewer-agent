import os
import shutil
import git
import stat



def _remove_readonly(func, path, exc_info):
    """
    Error handler for shutil.rmtree on Windows.
    Git marks some files (e.g. inside .git/objects) as read-only,
    which blocks normal deletion. This clears that flag and retries.
    """
    os.chmod(path, stat.S_IWRITE)
    func(path)


def clone_repo_node(state: dict) -> dict:
    print("🔻 [1] clone_repo_node running...")

    repo_url = state["repo_url"]
    repo_id = state["repo_id"]

    # Step 1: Build a unique local folder path for this repo
    local_path = os.path.abspath(os.path.join("tmp_repos", repo_id))

    # Step 2: If a previous clone exists, delete it automatically (no user prompt — backend runs unattended)
    if os.path.exists(local_path):
        print(f"   Found old folder at {local_path}, removing it first...")
        shutil.rmtree(local_path, onerror=_remove_readonly)

    # Step 3: Try to clone the repo, handle failure politely
    try:
        print(f"   Cloning {repo_url} into {local_path} ...")
        git.Repo.clone_from(repo_url, local_path)
    except Exception as e:
        print(f"   ❌ Failed to clone repo: {e}")
        state["local_path"] = ""
        state["language"] = "unknown"
        state["readme_summary"] = "Clone failed — repo may be private, deleted, or URL is invalid."
        return state

    # Step 4: Detect primary language by counting file extensions
    language = detect_language(local_path)

    # Step 5: Read README if available
    readme_summary = read_readme(local_path)

    # Step 6: Save results into state
    state["local_path"] = local_path
    state["language"] = language
    state["readme_summary"] = readme_summary

    print(f"   ✅ Cloned successfully. Detected language: {language}")
    return state


def detect_language(path: str) -> str:
    """Counts file extensions to guess the primary language."""
    counts = {"python": 0, "javascript": 0, "typescript": 0, "java": 0}

    for root, _, files in os.walk(path):
        if ".git" in root:
            continue
        for f in files:
            if f.endswith(".py"):
                counts["python"] += 1
            elif f.endswith(".js") or f.endswith(".jsx"):
                counts["javascript"] += 1
            elif f.endswith(".ts") or f.endswith(".tsx"):
                counts["typescript"] += 1
            elif f.endswith(".java"):
                counts["java"] += 1

    if not any(counts.values()):
        return "unknown"

    return max(counts, key=counts.get)


def read_readme(path: str) -> str:
    """Reads README.md if present, returns first 500 characters as a summary."""
    for filename in ["README.md", "readme.md", "Readme.md"]:
        readme_path = os.path.join(path, filename)
        if os.path.exists(readme_path):
            with open(readme_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            return content[:500]

    return "No README found."