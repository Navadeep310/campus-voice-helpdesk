"""API, SSE streaming, UI asset, refusal, conflict, and 3-turn context verification."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from fastapi.testclient import TestClient
from main import app


def stream_query(client: TestClient, question: str, lang: str = "auto", history: list | None = None):
    events = []
    with client.stream(
        "POST",
        "/ask/stream",
        json={"question": question, "lang": lang, "history": history or []},
    ) as resp:
        assert resp.status_code == 200
        for line in resp.iter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))
    sources_evt = [e for e in events if e["type"] == "sources"][-1]
    done_evt = [e for e in events if e["type"] == "done"][-1]
    return sources_evt, done_evt


def main():
    client = TestClient(app)

    # 1. Static UI & Admin assets
    for path in ["/", "/admin", "/static/style.css", "/static/motion.js", "/static/app.js"]:
        r = client.get(path)
        assert r.status_code == 200, f"{path} failed with {r.status_code}"
    print("[PASS] UI & Admin static routes returned 200 OK", flush=True)

    # 2. Health & Document listing
    health = client.get("/health").json()
    assert health["ollama_ok"] is True, "Ollama must be running"
    assert health["indexed_files"] >= 6
    assert health["indexed_chunks"] >= 18
    docs = client.get("/documents").json()
    assert len(docs["files"]) >= 6
    print(
        f"[PASS] Health OK (model={health['chat_model']}, threshold={health['sim_threshold']}, "
        f"files={health['indexed_files']}, chunks={health['indexed_chunks']})",
        flush=True,
    )

    # 3. Conflict streaming test
    src1, done1 = stream_query(client, "What is the supplementary exam fee per subject?")
    assert not done1["refused"]
    assert len(src1.get("conflicts", [])) >= 1
    assert "1,200" in done1["answer"] and "1,500" in done1["answer"]
    print(f"[PASS] Conflict SSE (ttfb={done1['first_token_s']}s): {done1['answer'][:110]}", flush=True)

    # 4. Unanswerable refusal test
    src2, done2 = stream_query(client, "What is the campus Wi-Fi password?")
    assert done2["refused"] is True
    assert "I could not find this in the college documents. Please ask the office." in done2["answer"]
    print(f"[PASS] Refusal SSE (ttfb={done2['first_token_s']}s): {done2['answer']}", flush=True)

    # 5. Telugu streaming test
    _, done3 = stream_query(client, "మొదటి సంవత్సరం బి.టెక్ క్లాసులు ఏ బ్లాక్‌లో జరుగుతాయి?")
    assert not done3["refused"] and done3["lang"] == "te"
    assert "A" in done3["answer"]
    print(f"[PASS] Telugu SSE (ttfb={done3['first_token_s']}s): {done3['answer'][:110]}", flush=True)

    # 6. Multi-turn context follow-up test
    hist = [
        {
            "question": "What is the annual tuition fee for B.Tech CSE?",
            "answer": "The annual tuition fee for B.Tech CSE is Rs. 95,000 [03_Fee_Schedule_Circular_2026.pdf, p.1].",
        }
    ]
    _, done4 = stream_query(client, "What is the annual tuition fee for ECE?", history=hist)
    assert not done4["refused"] and "85,000" in done4["answer"]
    print(f"[PASS] Follow-up SSE (ttfb={done4['first_token_s']}s): {done4['answer'][:110]}", flush=True)

    print("\nALL PHASE 4 API & STREAMING CHECKS PASSED.", flush=True)


if __name__ == "__main__":
    main()
