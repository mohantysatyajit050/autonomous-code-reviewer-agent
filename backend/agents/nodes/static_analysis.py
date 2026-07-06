import json
import subprocess


def run_pylint_on_file(file_path: str) -> list[dict]:
    """
    Runs pylint on a single file and returns a list of issues.
    Uses pylint's JSON output format for easy parsing.
    """
    try:
        result = subprocess.run(
            ["pylint", file_path, "--output-format=json"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except FileNotFoundError:
        # pylint itself isn't installed / not on PATH
        raise RuntimeError(
            "pylint is not installed or not found on PATH. Run: pip install pylint"
        )
    except subprocess.TimeoutExpired:
        return [{"line": 0, "severity": "error", "message": "pylint timed out on this file"}]

    if not result.stdout.strip():
        # No output usually means no issues found
        return []

    try:
        raw_issues = json.loads(result.stdout)
    except json.JSONDecodeError:
        return [{"line": 0, "severity": "error", "message": "Could not parse pylint output"}]

    issues = []
    for item in raw_issues:
        issues.append({
            "line": item.get("line", 0),
            "severity": item.get("type", "unknown"),  # e.g. "warning", "error", "convention"
            "message": item.get("message", ""),
        })

    return issues


def static_analysis_node(state: dict) -> dict:
    print("🔻 [4] static_analysis_node running...")

    files = state.get("files", [])
    static_issues = {}

    for file_path in files:
        # Only lint Python files for now — pylint doesn't understand JS/TS/Java
        if not file_path.endswith(".py"):
            continue

        try:
            issues = run_pylint_on_file(file_path)
        except RuntimeError as e:
            # pylint isn't installed at all — stop and surface this clearly,
            # since it affects every file, not just one
            print(f"   ❌ {e}")
            state["static_issues"] = {}
            return state

        if issues:
            static_issues[file_path] = issues

    state["static_issues"] = static_issues
    total_issues = sum(len(v) for v in static_issues.values())
    print(f"   ✅ Analyzed {len(files)} file(s), found {total_issues} issue(s) across {len(static_issues)} file(s).")

    return state