from typing import TypedDict, List, Optional, Any


class ReviewState(TypedDict):
    # Input
    repo_url: str
    repo_id: str

    # After clone_repo node
    local_path: str
    language: str
    readme_summary: str

    # After scan_files node
    files: List[str]
    file_tree: str
    total_loc: int

    # After embed_codebase node (RAG)
    vectorstore: Optional[Any]   # Chroma vectorstore instance
    chunks_indexed: int

    # After static_analysis node
    static_issues: dict

    # After llm_review node
    llm_feedback: dict

    # After cross_file_analysis node
    cross_file_issues: List[str]

    # After generate_report node
    final_report: str
    overall_score: int