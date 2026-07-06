def calculate_score(static_issues: dict, llm_feedback: dict, cross_file_issues: list, total_files: int) -> tuple[int, str]:
    """
    Starts at 100 and deducts points based on the AVERAGE severity-weighted
    issues per file, not the raw total — so larger codebases with proportionally
    the same issue rate aren't unfairly punished more than smaller ones.
    """
    score = 100.0
    total_files = max(total_files, 1)  # avoid division by zero

    static_weights = {"error": 5, "warning": 2, "convention": 0.5, "refactor": 1}
    static_penalty = 0
    for file_issues in static_issues.values():
        for issue in file_issues:
            severity = issue.get("severity", "warning")
            static_penalty += static_weights.get(severity, 1)

    llm_weights = {"high": 6, "medium": 2, "low": 0.5}
    llm_penalty = 0
    for feedback in llm_feedback.values():
        for issue in feedback.get("issues", []):
            severity = issue.get("severity", "low")
            llm_penalty += llm_weights.get(severity, 1)

    # Normalize: penalty per file, not raw total, then scale to a reasonable range
    avg_static_penalty = (static_penalty / total_files) * 3
    avg_llm_penalty = (llm_penalty / total_files) * 3

    score -= avg_static_penalty
    score -= avg_llm_penalty

    for issue in cross_file_issues:
        if issue.get("type") == "circular_import":
            score -= 8

    score = max(0, min(100, round(score)))

    if score >= 90:
        grade = "A"
    elif score >= 80:
        grade = "B"
    elif score >= 70:
        grade = "C"
    elif score >= 60:
        grade = "D"
    else:
        grade = "F"

    return score, grade

def build_markdown_report(state: dict, score: int, grade: str) -> str:
    lines = []

    lines.append("# Code Review Report\n")

    # Overview
    lines.append("## Overview")
    lines.append(f"- **Language detected:** {state.get('language', 'unknown')}")
    lines.append(f"- **Files scanned:** {state.get('total_loc', 0)}")
    lines.append(f"- **README summary:** {state.get('readme_summary', 'N/A')}\n")

    # Score
    lines.append("## Overall Score")
    lines.append(f"**{score}/100 — Grade {grade}**\n")

    # Static analysis
    static_issues = state.get("static_issues", {})
    total_static = sum(len(v) for v in static_issues.values())
    lines.append("## Static Analysis (pylint)")
    lines.append(f"Found {total_static} issue(s) across {len(static_issues)} file(s).\n")
    for file_path, issues in static_issues.items():
        lines.append(f"### {file_path}")
        for issue in issues:
            lines.append(f"- Line {issue['line']} [{issue['severity']}]: {issue['message']}")
        lines.append("")

    # LLM review
    llm_feedback = state.get("llm_feedback", {})
    lines.append("## Code Review (LLM)")
    for file_path, feedback in llm_feedback.items():
        lines.append(f"### {file_path}")
        lines.append(f"{feedback.get('summary', '')}\n")
        for issue in feedback.get("issues", []):
            lines.append(f"- [{issue.get('severity')}] {issue.get('message')}")
        lines.append("")

    # Cross-file
    cross_file_issues = state.get("cross_file_issues", [])
    lines.append("## Cross-File & Architecture Analysis")
    for issue in cross_file_issues:
        if issue["type"] == "circular_import":
            lines.append(f"- ⚠️ Circular import: {issue['message']}")
        elif issue["type"] == "architecture_note":
            lines.append(f"- 🏗️ {issue['message']}")
    lines.append("")

    return "\n".join(lines)


def generate_report_node(state: dict) -> dict:
    print("🔻 [7] generate_report_node running...")

    score, grade = calculate_score(
        state.get("static_issues", {}),
        state.get("llm_feedback", {}),
        state.get("cross_file_issues", []),
        len(state.get("files", [])),
    )

    report = build_markdown_report(state, score, grade)

    state["final_report"] = report
    state["overall_score"] = score

    print(f"   ✅ Report generated. Overall score: {score}/100 (Grade {grade})")
    return state