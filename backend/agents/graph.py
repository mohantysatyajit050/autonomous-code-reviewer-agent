from dotenv import load_dotenv
load_dotenv()


from langgraph.graph import StateGraph, END
from agents.state import ReviewState
from agents.nodes.clone_repo import clone_repo_node
from agents.nodes.scan_files import scan_files_node as scan_files_core
from agents.nodes.static_analysis import static_analysis_node as static_analysis_core
from agents.nodes.embed_codebase import embed_codebase_node as embed_codebase_core
from agents.nodes.llm_review import llm_review_node as llm_review_core
from agents.nodes.cross_file import cross_file_node as cross_file_core
from agents.nodes.generate_report import generate_report_node as generate_report_core

# ─────────────────────────────────────────────
# Wrapper for scan_files — adapts your real
# scan_files_node(repo_path) -> list[dict]
# into the state-in/state-out shape LangGraph needs.
# ─────────────────────────────────────────────

def scan_files_node(state: ReviewState) -> ReviewState:
    print("🔻 [2] scan_files_node running...")
    repo_path = state["local_path"]

    if not repo_path:
        print("   Skipping scan — no valid local_path (clone likely failed).")
        state["files"] = []
        state["file_tree"] = ""
        state["total_loc"] = 0
        return state

    discovered = scan_files_core(repo_path)

    state["files"] = [f["path"] for f in discovered]
    state["file_tree"] = "\n".join(f["path"] for f in discovered)
    state["total_loc"] = len(discovered)

    print(f"   ✅ Found {len(discovered)} file(s).")
    return state


# ─────────────────────────────────────────────
# Wrapper for static_analysis — your real
# static_analysis_node already matches the
# state -> state shape, so this just delegates.
# ─────────────────────────────────────────────

def static_analysis_node(state: ReviewState) -> ReviewState:
    return static_analysis_core(state)


# ─────────────────────────────────────────────
# Wrapper for embed_codebase — your real
# embed_codebase_node already matches the
# state -> state shape, so this just delegates.
# ─────────────────────────────────────────────

def embed_codebase_node(state: ReviewState) -> ReviewState:
    return embed_codebase_core(state)


# ─────────────────────────────────────────────
# Still-placeholder nodes
# ─────────────────────────────────────────────

def llm_review_node(state: ReviewState) -> ReviewState:
    return llm_review_core(state)


def cross_file_node(state: ReviewState) -> ReviewState:
    return cross_file_core(state)


def generate_report_node(state: ReviewState) -> ReviewState:
    return generate_report_core(state)


# ─────────────────────────────────────────────
# Build the LangGraph StateGraph
# ─────────────────────────────────────────────

def build_graph():
    graph = StateGraph(ReviewState)

    graph.add_node("clone_repo", clone_repo_node)
    graph.add_node("scan_files", scan_files_node)
    graph.add_node("embed_codebase", embed_codebase_node)
    graph.add_node("static_analysis", static_analysis_node)
    graph.add_node("llm_review", llm_review_node)
    graph.add_node("cross_file_analysis", cross_file_node)
    graph.add_node("generate_report", generate_report_node)

    graph.set_entry_point("clone_repo")

    graph.add_edge("clone_repo", "scan_files")
    graph.add_edge("scan_files", "embed_codebase")
    graph.add_edge("embed_codebase", "static_analysis")
    graph.add_edge("static_analysis", "llm_review")
    graph.add_edge("llm_review", "cross_file_analysis")
    graph.add_edge("cross_file_analysis", "generate_report")
    graph.add_edge("generate_report", END)

    return graph.compile()


# ─────────────────────────────────────────────
# Quick test (run this file directly to test flow)
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app = build_graph()

    initial_state: ReviewState = {
        "repo_url": "https://github.com/mohantysatyajit050/autonomous-code-reviewer-agent",
        "repo_id": "my_own_repo_test",
        "local_path": "",
        "language": "",
        "readme_summary": "",
        "files": [],
        "file_tree": "",
        "total_loc": 0,
        "vectorstore": None,
        "chunks_indexed": 0,
        "static_issues": {},
        "llm_feedback": {},
        "cross_file_issues": [],
        "final_report": "",
        "overall_score": 0,
    }

    result = app.invoke(initial_state)

    print("\n✅ FINAL STATE:")
    print(result["final_report"])
    print("\nFiles found:", result["total_loc"])
    print("Language detected:", result["language"])
    print("Static issues found in", len(result["static_issues"]), "file(s)")

    print("\n📋 LLM review detail:")
    for file_path, feedback in result["llm_feedback"].items():
        print(f"\n{file_path}")
        print(f"  Summary: {feedback.get('summary')}")
        for issue in feedback.get("issues", []):
            print(f"  [{issue.get('severity')}] {issue.get('message')}")

    print("\n🔗 Cross-file analysis detail:")
    for issue in result["cross_file_issues"]:
        print(f"\n[{issue['type']}]")
        print(f"Files: {issue['files']}")
        print(f"Message: {issue['message']}")