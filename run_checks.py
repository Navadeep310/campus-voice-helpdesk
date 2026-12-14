"""One-command verification suite for Campus Voice Helpdesk.
Runs:
  1. Demo College document extraction sanity check
  2. 45-question hybrid retrieval recall check (EN/TE/HI + conflicts)
  3. End-to-end API, UI/Admin routes, SSE streaming, conflict, refusal & multi-turn tests
  4. Optional --full-eval to run full 45-question generation benchmark
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from eval_rag import evaluate, evaluate_retrieval_only
from rag import extract_text_from_file
from tests.test_api import main as run_api_tests

DOCS_DIR = Path(__file__).resolve().parent / "documents"


def check_documents() -> None:
    files = sorted(p for p in DOCS_DIR.iterdir() if p.suffix.lower() in {".pdf", ".docx"})
    assert len(files) >= 6, f"Expected at least 6 documents in {DOCS_DIR}, found {len(files)}"
    for f in files:
        info = extract_text_from_file(f)
        min_pages = 2 if f.name.startswith(("01_", "02_", "03_", "04_", "05_", "06_")) else 1
        assert info["page_count"] >= min_pages, f"{f.name} extracted fewer than {min_pages} page(s)"
        print(f"  [DOC OK] {f.name}: {info['page_count']} pages, date={info['date']}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all Campus Voice Helpdesk checks.")
    parser.add_argument("--full-eval", action="store_true", help="Also run full 45-question LLM evaluation")
    args = parser.parse_args()

    print("=== 1/3 Checking Demo College Documents ===", flush=True)
    check_documents()

    print("\n=== 2/3 Checking Hybrid Retrieval Recall (45 Questions) ===", flush=True)
    retr = evaluate_retrieval_only()
    assert retr["retrieval_recall_at_5"] >= 95.0, f"Low retrieval recall: {retr}"

    print("\n=== 3/3 Running FastAPI + SSE Streaming + UI Tests ===", flush=True)
    run_api_tests()

    if args.full_eval:
        print("\n=== 4/4 Running Full 45-Question LLM Evaluation ===", flush=True)
        summary = evaluate()
        assert summary["answerable_plus_conflict_rate"] >= 85.0
        assert summary["refusal_rate"] >= 90.0

    print("\nALL CHECKS PASSED.", flush=True)


if __name__ == "__main__":
    main()
