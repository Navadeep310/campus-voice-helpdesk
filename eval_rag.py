"""Evaluation script for Campus Voice Helpdesk.
Measures answerable accuracy, citation accuracy, conflict detection,
refusal rate, and first-token latency across English, Telugu, and Hindi.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from rag import (
    DEFAULT_CHAT_MODEL,
    DEFAULT_SIM_THRESHOLD,
    HybridRAGIndex,
    ask_question,
)


BASE_DIR = Path(__file__).resolve().parent
DOCS_PATH = BASE_DIR / "documents"
INDEX_PATH = BASE_DIR / "data" / "index.json"
QUESTIONS_PATH = BASE_DIR / "tests" / "eval_questions.json"
REPORT_PATH = BASE_DIR / "data" / "eval_report.json"

CITATION_RE = re.compile(r"\[([^,\[\]]+?\.(?:pdf|docx))\s*,\s*p\.?\s*(\d+)(?:\s*\|[^\[\]]*)?\]", re.IGNORECASE)


def normalize_num(text: str) -> str:
    return text.lower().replace(",", "").replace(" ", "")


def check_target_script(answer: str, lang: str) -> bool:
    if lang == "te":
        return sum(1 for c in answer if "\u0C00" <= c <= "\u0C7F") >= 4
    if lang == "hi":
        return sum(1 for c in answer if "\u0900" <= c <= "\u097F") >= 4
    return True


def check_citation_contains_fact(index: HybridRAGIndex, answer: str, source_verify: list[str]) -> bool:
    matches = CITATION_RE.findall(answer)
    if not matches:
        return False
    page_texts: dict[tuple[str, int], str] = {}
    for it in index.items:
        key = (it["file"].lower(), int(it["page"]))
        page_texts[key] = page_texts.get(key, "") + " " + it["text"]

    for fname, page_str in matches:
        txt = page_texts.get((fname.strip().lower(), int(page_str)), "")
        if not txt:
            continue
        txt_norm = normalize_num(txt)
        if any(normalize_num(sv) in txt_norm for sv in source_verify):
            return True
    return False


def load_index(rebuild_index: bool) -> HybridRAGIndex:
    index = HybridRAGIndex(INDEX_PATH)
    if rebuild_index or not index.items:
        print(f"Building hybrid index from {DOCS_PATH}...", flush=True)
        stats = index.build_from_folder(DOCS_PATH)
        print(f"Indexed {stats['files']} files, {stats['chunks']} chunks.", flush=True)
    return index


def evaluate_retrieval_only(rebuild_index: bool = False) -> dict:
    """Fast retrieval-only check across all 45 questions (no LLM generation)."""
    index = load_index(rebuild_index)
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    hits_ok = 0
    ans_total = 0
    ans_cos, unans_cos = [], []

    for q in questions:
        res = index.search(q["question"], top_k=5)
        max_cos = res["max_cosine"]
        cat = q["category"]
        if cat == "unanswerable":
            unans_cos.append(max_cos)
            print(f"[RETR] {q['id']} ({q['lang']}/unans) max_cos={max_cos:.3f}", flush=True)
        elif cat == "answerable":
            ans_total += 1
            ans_cos.append(max_cos)
            top_pages = [(h["file"], h["page"]) for h in res["hits"]]
            found = (q["expected_file"], q["expected_page"]) in top_pages
            if found:
                hits_ok += 1
            print(
                f"[RETR {'OK' if found else 'MISS'}] {q['id']} ({q['lang']}) max_cos={max_cos:.3f} "
                f"expected=({q['expected_file']}, p.{q['expected_page']}) got={[(h['file'], h['page']) for h in res['hits'][:3]]}",
                flush=True,
            )
        else:
            ans_total += 1
            ans_cos.append(max_cos)
            got_files = {h["file"] for h in res["hits"]}
            found = all(ef in got_files for ef in q["expected_files"])
            if found:
                hits_ok += 1
            print(
                f"[RETR {'OK' if found else 'MISS'}] {q['id']} ({q['lang']}/conflict) max_cos={max_cos:.3f} "
                f"expected={q['expected_files']} got={sorted(got_files)}",
                flush=True,
            )

    summary = {
        "retrieval_recall_at_5": round(100.0 * hits_ok / ans_total, 1) if ans_total else 0.0,
        "answerable_min_cos": min(ans_cos) if ans_cos else 0.0,
        "answerable_avg_cos": round(sum(ans_cos) / len(ans_cos), 4) if ans_cos else 0.0,
        "unanswerable_max_cos": max(unans_cos) if unans_cos else 0.0,
        "unanswerable_avg_cos": round(sum(unans_cos) / len(unans_cos), 4) if unans_cos else 0.0,
    }
    print("\n=== RETRIEVAL SUMMARY ===", flush=True)
    for k, v in summary.items():
        print(f"  {k}: {v}", flush=True)
    return summary


def evaluate(
    chat_model: str = DEFAULT_CHAT_MODEL,
    sim_threshold: float = DEFAULT_SIM_THRESHOLD,
    rebuild_index: bool = False,
    limit: int = 0,
    ids: list[str] | None = None,
) -> dict:
    index = load_index(rebuild_index)

    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    if ids:
        id_set = set(ids)
        questions = [q for q in questions if q["id"] in id_set]
    elif limit > 0:
        questions = questions[:limit]
    results = []

    for q in questions:
        res = ask_question(
            index=index,
            question=q["question"],
            lang=q["lang"],
            chat_model=chat_model,
            sim_threshold=sim_threshold,
        )
        ans = res["answer"]
        ans_norm = normalize_num(ans)
        cat = q["category"]

        if cat == "answerable":
            fact_ok = (
                (not res["refused"])
                and check_target_script(ans, q["lang"])
                and any(normalize_num(exp) in ans_norm for exp in q["expected_any"])
            )
            cite_ok = (not res["refused"]) and check_citation_contains_fact(
                index, ans, q["source_verify"]
            )
            passed = fact_ok
        elif cat == "conflict":
            # Must not refuse, must mention both conflicting values and cite both files (or mention conflict)
            both_vals = all(normalize_num(exp) in ans_norm for exp in q["expected_all"])
            cites_found = {fname.lower() for fname, _ in CITATION_RE.findall(ans)}
            both_files = all(ef.lower() in cites_found or ef.lower() in ans.lower() for ef in q["expected_files"])
            fact_ok = (not res["refused"]) and check_target_script(ans, q["lang"]) and both_vals
            cite_ok = both_files
            passed = fact_ok and cite_ok
        else:  # unanswerable
            fact_ok = res["refused"]
            cite_ok = True
            passed = res["refused"]

        results.append(
            {
                "id": q["id"],
                "lang": q["lang"],
                "category": cat,
                "question": q["question"],
                "passed": passed,
                "fact_ok": fact_ok,
                "cite_ok": cite_ok,
                "refused": res["refused"],
                "max_cosine": res["max_cosine"],
                "first_token_s": res["first_token_s"],
                "total_s": res["total_s"],
                "answer": ans,
            }
        )
        status = "PASS" if passed else "FAIL"
        print(
            f"[{status}] {q['id']} ({q['lang']}/{cat}) "
            f"cos={res['max_cosine']:.3f} ttfb={res['first_token_s']:.2f}s | {ans[:90].replace(chr(10), ' ')}",
            flush=True,
        )

    ans_rows = [r for r in results if r["category"] in {"answerable", "conflict"}]
    only_ans = [r for r in results if r["category"] == "answerable"]
    conf_rows = [r for r in results if r["category"] == "conflict"]
    unans_rows = [r for r in results if r["category"] == "unanswerable"]

    def rate(rows, key="passed"):
        return round(100.0 * sum(1 for r in rows if r[key]) / len(rows), 1) if rows else 0.0

    non_refused_times = [r["first_token_s"] for r in ans_rows if not r["refused"]]
    avg_ttfb = round(sum(non_refused_times) / len(non_refused_times), 2) if non_refused_times else 0.0
    max_ttfb = round(max(non_refused_times), 2) if non_refused_times else 0.0

    summary = {
        "model": chat_model,
        "sim_threshold": sim_threshold,
        "total_questions": len(results),
        "answerable_plus_conflict_rate": rate(ans_rows, "passed"),
        "answerable_only_rate": rate(only_ans, "passed"),
        "conflict_rate": rate(conf_rows, "passed"),
        "citation_accuracy": rate(ans_rows, "cite_ok"),
        "refusal_rate": rate(unans_rows, "passed"),
        "en_answerable_rate": rate([r for r in ans_rows if r["lang"] == "en"], "passed"),
        "te_answerable_rate": rate([r for r in ans_rows if r["lang"] == "te"], "passed"),
        "hi_answerable_rate": rate([r for r in ans_rows if r["lang"] == "hi"], "passed"),
        "avg_first_token_s": avg_ttfb,
        "max_first_token_s": max_ttfb,
        "results": results,
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== EVALUATION SUMMARY ===")
    for k, v in summary.items():
        if k != "results":
            print(f"  {k}: {v}")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_CHAT_MODEL)
    parser.add_argument("--threshold", type=float, default=DEFAULT_SIM_THRESHOLD)
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--ids", default="")
    parser.add_argument("--retrieval-only", action="store_true")
    args = parser.parse_args()
    if args.retrieval_only:
        evaluate_retrieval_only(rebuild_index=args.rebuild)
    else:
        id_list = [x.strip() for x in args.ids.split(",") if x.strip()] or None
        evaluate(
            chat_model=args.model,
            sim_threshold=args.threshold,
            rebuild_index=args.rebuild,
            limit=args.limit,
            ids=id_list,
        )
