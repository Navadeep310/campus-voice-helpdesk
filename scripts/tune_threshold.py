"""Phase 3 benchmark runner: compares candidate Ollama models on the 45-question
test set and sweeps similarity thresholds to pick the best accuracy/latency balance.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from eval_rag import evaluate

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MODELS = ["gemma3:1b", "qwen2.5:1.5b", "qwen2.5:3b"]
THRESHOLDS = [0.40, 0.45, 0.48, 0.50, 0.52, 0.55]


def sweep_thresholds(results: list[dict]) -> list[dict]:
    rows = []
    for th in THRESHOLDS:
        ans_rows = [r for r in results if r["category"] in {"answerable", "conflict"}]
        unans_rows = [r for r in results if r["category"] == "unanswerable"]

        ans_pass = sum(1 for r in ans_rows if r["max_cosine"] >= th and r["passed"])
        cite_pass = sum(1 for r in ans_rows if r["max_cosine"] >= th and r["cite_ok"])
        te_rows = [r for r in ans_rows if r["lang"] == "te"]
        hi_rows = [r for r in ans_rows if r["lang"] == "hi"]
        en_rows = [r for r in ans_rows if r["lang"] == "en"]

        te_pass = sum(1 for r in te_rows if r["max_cosine"] >= th and r["passed"])
        hi_pass = sum(1 for r in hi_rows if r["max_cosine"] >= th and r["passed"])
        en_pass = sum(1 for r in en_rows if r["max_cosine"] >= th and r["passed"])
        unans_pass = sum(1 for r in unans_rows if (r["max_cosine"] < th) or r["refused"])

        rows.append(
            {
                "threshold": th,
                "ans_rate": round(100 * ans_pass / len(ans_rows), 1),
                "en_rate": round(100 * en_pass / len(en_rows), 1),
                "te_rate": round(100 * te_pass / len(te_rows), 1),
                "hi_rate": round(100 * hi_pass / len(hi_rows), 1),
                "cite_rate": round(100 * cite_pass / len(ans_rows), 1),
                "refusal_rate": round(100 * unans_pass / len(unans_rows), 1),
            }
        )
    return rows


def print_comparison(all_reports: dict[str, dict]) -> None:
    print("\n\n=== MODEL COMPARISON (threshold=0.40) ===", flush=True)
    header = (
        f"{'Model':<14} | {'Ans%':>5} | {'EN%':>5} | {'TE%':>5} | {'HI%':>5} | "
        f"{'Confl%':>6} | {'Cite%':>5} | {'Refus%':>6} | {'AvgTTFB':>7}"
    )
    print(header, flush=True)
    print("-" * len(header), flush=True)
    for model, rep in all_reports.items():
        print(
            f"{model:<14} | {rep['answerable_plus_conflict_rate']:>5.1f} | "
            f"{rep['en_answerable_rate']:>5.1f} | {rep['te_answerable_rate']:>5.1f} | "
            f"{rep['hi_answerable_rate']:>5.1f} | {rep['conflict_rate']:>6.1f} | "
            f"{rep['citation_accuracy']:>5.1f} | {rep['refusal_rate']:>6.1f} | "
            f"{rep['avg_first_token_s']:>6.2f}s",
            flush=True,
        )

    print("\n=== THRESHOLD TUNING SWEEP ===", flush=True)
    for model, rep in all_reports.items():
        print(f"\nModel: {model}", flush=True)
        for row in sweep_thresholds(rep["results"]):
            print(
                f"  th={row['threshold']:.2f} -> Ans={row['ans_rate']:>5.1f}% "
                f"(EN={row['en_rate']}%, TE={row['te_rate']}%, HI={row['hi_rate']}%) | "
                f"Cite={row['cite_rate']:>5.1f}% | Refusal={row['refusal_rate']:>5.1f}%",
                flush=True,
            )


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default=",".join(MODELS))
    parser.add_argument("--combine-only", action="store_true")
    args = parser.parse_args()
    models = [m.strip() for m in args.models.split(",") if m.strip()]

    all_reports = {}
    if args.combine_only:
        for model in models:
            p = DATA_DIR / f"eval_{model.replace(':', '_')}.json"
            if p.exists():
                all_reports[model] = json.loads(p.read_text(encoding="utf-8"))
        print_comparison(all_reports)
        return

    for model in models:
        print(f"\n==================== BENCHMARKING {model} ====================", flush=True)
        report = evaluate(chat_model=model, sim_threshold=0.40, rebuild_index=False)
        safe_name = model.replace(":", "_")
        out_path = DATA_DIR / f"eval_{safe_name}.json"
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        all_reports[model] = report

    print_comparison(all_reports)


if __name__ == "__main__":
    main()
