# Windows PowerShell launcher for Campus Voice Helpdesk
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "Checking local Ollama models..." -ForegroundColor Cyan
ollama list | Out-Null

# Pre-warm embedding + chat models so first visitor gets fast response
Write-Host "Pre-warming bge-m3 and gemma3:4b..." -ForegroundColor Cyan
& "$Root\.venv\Scripts\python.exe" -c "import httpx; httpx.post('http://127.0.0.1:11434/api/embeddings', json={'model':'bge-m3','prompt':'warmup','keep_alive':'60m'}, timeout=60); httpx.post('http://127.0.0.1:11434/api/chat', json={'model':'gemma3:4b','messages':[{'role':'user','content':'hi'}],'stream':False,'keep_alive':'60m','options':{'num_predict':1}}, timeout=120)"

Write-Host "Starting Campus Voice Helpdesk at http://127.0.0.1:8000 ..." -ForegroundColor Green
& "$Root\.venv\Scripts\uvicorn.exe" main:app --host 127.0.0.1 --port 8000
