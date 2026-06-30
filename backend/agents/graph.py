from langgraph.graph import StateGraph, END
from agents.state import ReviewState
from agents.nodes.clone_repo import clone_repo_node

# ──────────────────────────────────────────────
# Placeholder node functions (we'll implement
# real logic in each one, step by step)
# ──────────────────────────────────────────────

def clone_repo_node(state: ReviewState) -> ReviewState:
    print("🔻 [1] clone_repo_node running...")
    # TODO: implement actual git clone logic
    state["local_path"] = f"/tmp/repos/{state['repo_id']}"
    state["language"] = "python"
    state["readme_summary"] = "Placeholder README summary"
    return state


def scan_files_node(state: ReviewState) -> ReviewState:
    print("🔻 [2] scan_files_node running...")
    # TODO: implement actual file scanning logic
    state["files"] = ["main.py", "utils.py"]
    state["file_tree"] = "main.py\nutils.py"
    state["total_loc"] = 100
    return state


def embed_codebase_node(state: ReviewState) -> ReviewState:
    print("🔻 [3] embed_codebase_node running...")
    # TODO: implement RAG indexing (ChromaDB + embeddings)
    state["vectorstore"] = None
    state["chunks_indexed"] = 0
    return state


def static_analysis_node(state: ReviewState) -> ReviewState:
    print("🔻 [4] static_analysis_node running...")
    # TODO: implement pylint/flake8 integration
    state["static_issues"] = {}
    return state


def llm_review_node(state: ReviewState) -> ReviewState:
    print("🔻 [5] llm_review_node running...")
    # TODO: implement Groq LLM review + RAG retrieval
    state["llm_feedback"] = {}
    return state


def cross_file_node(state: ReviewState) -> ReviewState:
    print("🔻 [6] cross_file_node running...")
    # TODO: implement cross-file architectural analysis
    state["cross_file_issues"] = []
    return state


def generate_report_node(state: ReviewState) -> ReviewState:
    print("🔻 [7] generate_report_node running...")
    # TODO: compile everything into final markdown report
    state["final_report"] = "# Placeholder Report\n\nReview pipeline ran successfully."
    state["overall_score"] = 0
    return state


# ──────────────────────────────────────────────
# Build the LangGraph StateGraph
# ──────────────────────────────────────────────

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


# ──────────────────────────────────────────────
# Quick test (run this file directly to test flow)
# ──────────────────────────────────────────────

if __name__ == "__main__":
    app = build_graph()

    initial_state: ReviewState = {
    "repo_url": "https://github.com/octocat/Hello-World",
    "repo_id": "hello_world_test",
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