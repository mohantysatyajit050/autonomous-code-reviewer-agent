import os
import re
import json


def extract_imports(file_path: str) -> list[str]:
    """
    Finds Python import statements in a file and returns the module names
    being imported. Simple regex-based approach — not a full AST parse,
    but good enough to catch the vast majority of real imports.
    """
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
    except OSError:
        return []

    imports = []
    for line in content.splitlines():
        line = line.strip()
        match = re.match(r"^(?:from|import)\s+([\w\.]+)", line)
        if match:
            imports.append(match.group(1))

    return imports


def build_dependency_map(files: list[str]) -> dict[str, list[str]]:
    """
    Maps each file to the list of local project modules it imports.
    Only keeps imports that match another file in this same project
    (ignores external libraries like 'os', 'langgraph', etc.)
    """
    # Build a lookup: module name -> file path, based on filenames in the project
    module_to_file = {}
    for f in files:
        if f.endswith(".py"):
            module_name = os.path.splitext(os.path.basename(f))[0]
            module_to_file[module_name] = f

    dependency_map = {}
    for file_path in files:
        if not file_path.endswith(".py"):
            continue

        raw_imports = extract_imports(file_path)
        local_deps = []
        for imp in raw_imports:
            # e.g. "agents.nodes.clone_repo" -> check last part "clone_repo"
            last_part = imp.split(".")[-1]
            if last_part in module_to_file and module_to_file[last_part] != file_path:
                local_deps.append(module_to_file[last_part])

        dependency_map[file_path] = local_deps

    return dependency_map


def find_circular_imports(dependency_map: dict[str, list[str]]) -> list[dict]:
    """
    Detects direct A-imports-B-and-B-imports-A cycles.
    (Simple 2-file cycle detection — not deep multi-file cycle detection,
    which would need a full graph traversal. Good enough for a first version.)
    """
    issues = []
    checked_pairs = set()

    for file_a, deps_a in dependency_map.items():
        for file_b in deps_a:
            pair = tuple(sorted([file_a, file_b]))
            if pair in checked_pairs:
                continue
            checked_pairs.add(pair)

            deps_b = dependency_map.get(file_b, [])
            if file_a in deps_b:
                issues.append({
                    "type": "circular_import",
                    "files": [file_a, file_b],
                    "message": f"{os.path.basename(file_a)} and {os.path.basename(file_b)} import each other."
                })

    return issues

def build_architecture_prompt(dependency_map: dict[str, list[str]]) -> str:
    lines = []
    for file_path, deps in dependency_map.items():
        dep_names = [os.path.basename(d) for d in deps] or ["no local dependencies"]
        lines.append(f"{os.path.basename(file_path)} imports: {', '.join(dep_names)}")

    dependency_summary = "\n".join(lines)

    return f"""You are a senior software architect. Below is a summary of which files
in a Python project import which other files.

{dependency_summary}

Based only on this dependency structure, comment on the overall architecture:
Is there tight coupling? Are responsibilities scattered? Any concerning patterns?
Keep it brief — 2-3 sentences. Respond ONLY in this JSON format:

{{"message": "your architectural observation"}}"""


def cross_file_node(state: dict) -> dict:
    print("🔻 [6] cross_file_node running...")

    files = state.get("files", [])
    py_files = [f for f in files if f.endswith(".py")]

    if not py_files:
        print("   No Python files to analyze.")
        state["cross_file_issues"] = []
        return state

    dependency_map = build_dependency_map(py_files)
    issues = find_circular_imports(dependency_map)

    # LLM architectural commentary — reuse the same Groq client pattern as llm_review_node
    from agents.nodes.llm_review import get_groq_client

    client = get_groq_client()
    if client is not None:
        try:
            prompt = build_architecture_prompt(dependency_map)
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
            )
            raw = response.choices[0].message.content.strip()
            cleaned = raw.removeprefix("```json").removesuffix("```").strip()
            parsed = json.loads(cleaned)

            issues.append({
                "type": "architecture_note",
                "files": py_files,
                "message": parsed.get("message", "")
            })
        except Exception as e:
            print(f"   Architecture commentary skipped: {e}")
    else:
        print("   ⚠️ GROQ_API_KEY missing — skipping architecture commentary.")

    state["cross_file_issues"] = issues
    print(f"   ✅ Cross-file analysis found {len(issues)} issue(s)/note(s).")
    return state