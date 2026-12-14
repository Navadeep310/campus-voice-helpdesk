#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

echo "Checking local Ollama..."
ollama list >/dev/null

echo "Pre-warming bge-m3 and gemma3:4b..."
.venv/bin/python -c "import httpx; httpx.post('http://127.0.0.1:11434/api/embeddings', json={'model':'bge-m3','prompt':'warmup','keep_alive':'60m'}, timeout=60); httpx.post('http://127.0.0.1:11434/api/chat', json={'model':'gemma3:4b','messages':[{'role':'user','content':'hi'}],'stream':False,'keep_alive':'60m','options':{'num_predict':1}}, timeout=120)"

echo "Starting Campus Voice Helpdesk at http://127.0.0.1:8000 ..."
exec .venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
