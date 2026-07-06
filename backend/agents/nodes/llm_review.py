import os
import time
from groq import Groq
from rag.retriever import retrieve_related_chunks

MAX_FILE_SIZE_CHARS = 8000  # skip files larger than this — too big for a single LLM call


def get_groq_client():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return None
    return Groq(api_key=api_key)


def build_review_prompt(file_path: str, code: str, related_context: list[str], static_issues: list[dict]) -> str:
    context_block = "\n---\n".join(related_context) if related_context else "No related code found."

    static_block = "\n".join(
        f"- Line {i['line']}: {i['message']}" for i in static_issues
    ) if static_issues else "None reported."

    return f"""You are a senior software engineer reviewing code for quality, structure, and design.

File: {file_path}

Code to review:
{code}

Related code elsewhere in this repo (for context only, do not review this part):
{context_block}

Automated linter already found these issues (do NOT repeat these):
{static_block}

Review this file for things a linter can't catch: unclear naming, poor structure,
functions doing too much, missing error handling, logic issues. Do not suggest fixes,
only describe problems. Respond ONLY in this exact JSON format, nothing else:

{{
  "summary": "one paragraph overall impression",
  "issues": [
    {{"severity": "high|medium|low", "message": "description of the issue"}}
  ]
}}"""


def review_single_file(client, file_path: str, code: str, related_context: list[str], static_issues: list[dict]) -> dict:
    prompt = build_review_prompt(file_path, code, related_context, static_issues)

    for attempt in range(2):  # try once, retry once on rate limit
        try:
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
            )
            raw_text = response.choices[0].message.content

            import json
            cleaned = raw_text.strip().removeprefix("```json").removesuffix("```").strip()
            return json.loads(cleaned)

        except Exception as e:
            error_str = str(e).lower()
            if "rate" in error_str or "429" in error_str:
                if attempt == 0:
                    print(f"   Rate limit hit on {file_path}, retrying once...")
                    time.sleep(3)
                    continue
                else:
                    return {"summary": "Skipped — rate limit reached, try again later or use another API key.", "issues": []}
            else:
                return {"summary": f"Skipped — review failed: {e}", "issues": []}

    return {"summary": "Skipped — unknown failure.", "issues": []}


def llm_review_node(state: dict) -> dict:
    print("🔻 [5] llm_review_node running...")

    client = get_groq_client()
    if client is None:
        print("   ⚠️ Warning: GROQ_API_KEY is missing. Skipping LLM review entirely.")
        state["llm_feedback"] = {}
        return state

    files = state.get("files", [])
    vectorstore_name = state.get("vectorstore")
    static_issues_all = state.get("static_issues", {})

    llm_feedback = {}

    for file_path in files:
        if not file_path.endswith(".py"):
            continue  # only reviewing Python for now, same as static_analysis

        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                code = f.read()
        except OSError as e:
            print(f"   Skipping unreadable file {file_path}: {e}")
            continue

        if not code.strip():
            continue  # empty file, nothing to review

        if len(code) > MAX_FILE_SIZE_CHARS:
            print(f"   Skipping {file_path} — file too large to review ({len(code)} chars).")
            llm_feedback[file_path] = {"summary": "Skipped — file too large to review.", "issues": []}
            continue

        related_context = retrieve_related_chunks(vectorstore_name, code) if vectorstore_name else []
        file_static_issues = static_issues_all.get(file_path, [])

        result = review_single_file(client, file_path, code, related_context, file_static_issues)
        llm_feedback[file_path] = result

    state["llm_feedback"] = llm_feedback
    print(f"   ✅ LLM review completed for {len(llm_feedback)} file(s).")
    return state