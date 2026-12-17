"""Windows per-user installer and local Campus Voice Helpdesk launcher."""
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
HOME = Path(os.environ.get("LOCALAPPDATA", ROOT)) / "CampusVoiceHelpdesk"
ENV = HOME / ".venv" / "Scripts"
URL = "http://127.0.0.1:8000"
OLLAMA = "http://127.0.0.1:11434"
os.environ.update(OLLAMA_HOST=OLLAMA, OLLAMA_URL=OLLAMA, CHAT_MODEL="gemma3:4b",
                  EMBED_MODEL="bge-m3", NO_PROXY="localhost,127.0.0.1")
client = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get(url):
    try:
        with client.open(url, timeout=2) as response:
            return json.load(response)
    except (OSError, ValueError):
        return {}


def ollama_path():
    exe = Path(os.environ["LOCALAPPDATA"]) / "Programs/Ollama/ollama.exe"
    return str(exe) if exe.exists() else shutil.which("ollama")


def ensure_models(install):
    exe = ollama_path()
    if not exe and install and "models" not in get(OLLAMA + "/api/tags"):
        if input("Install Ollama using winget? [y/N] ").lower() == "y":
            subprocess.run(["winget", "install", "-e", "--id", "Ollama.Ollama"], check=True)
            exe = ollama_path()
    tags = get(OLLAMA + "/api/tags")
    if "models" not in tags and exe:
        subprocess.Popen([exe, "serve"], creationflags=subprocess.CREATE_NO_WINDOW,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(30):
            time.sleep(1)
            tags = get(OLLAMA + "/api/tags")
            if "models" in tags:
                break
    if "models" not in tags:
        raise RuntimeError("Install and start Ollama from ollama.com/download/windows, then retry.")
    names = {m["name"].removesuffix(":latest") for m in tags["models"]}
    for model in ("bge-m3", "gemma3:4b"):
        if model not in names:
            if not install or not exe:
                raise RuntimeError("Run ollama pull " + model + " and reopen the app.")
            subprocess.run([exe, "pull", model], check=True)


def install():
    HOME.mkdir(parents=True, exist_ok=True)
    ensure_models(True)
    subprocess.run([sys.executable, "-m", "venv", str(HOME / ".venv")], check=True)
    subprocess.run([str(ENV / "python.exe"), "-m", "pip", "install", "-r",
                    str(ROOT / "requirements.txt")], check=True)
    for name in ("main.py", "rag.py", "desktop.py", "requirements.txt"):
        shutil.copy2(ROOT / name, HOME / name)
    shutil.copytree(ROOT / "static", HOME / "static", dirs_exist_ok=True)
    if not (HOME / "documents").exists():
        shutil.copytree(ROOT / "documents", HOME / "documents")
    shortcut = r"""
    $ErrorActionPreference = 'Stop'
    $root = Join-Path $env:LOCALAPPDATA 'CampusVoiceHelpdesk'
    $path = Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Campus Voice Helpdesk.lnk'
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
    $link.TargetPath = Join-Path $root '.venv\Scripts\pythonw.exe'
    $link.Arguments = 'desktop.py'
    $link.WorkingDirectory = $root
    $link.IconLocation = (Join-Path $root "static\campus.ico") + ",0"
    $link.Save()
    """
    subprocess.run(["powershell.exe", "-NoProfile", "-Command", shortcut], check=True)
    print("Installed. First launch indexes the demo documents. This may take a few minutes.")
    subprocess.Popen([str(ENV / "pythonw.exe"), "desktop.py"], cwd=HOME)


def open_app():
    for folder in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        edge = Path(os.environ.get(folder, "")) / "Microsoft/Edge/Application/msedge.exe"
        if edge.is_file():
            subprocess.Popen([str(edge), "--app=" + URL])
            return
    import webbrowser
    webbrowser.open(URL)


def launch():
    import tkinter as tk
    import uvicorn
    os.chdir(ROOT)
    if get(URL + "/health").get("chat_model") == "gemma3:4b" and \
            get(URL + "/openapi.json").get("info", {}).get("title") == "Campus Voice Helpdesk":
        open_app()
        return
    window = tk.Tk()
    window.iconbitmap(str(ROOT / "static" / "campus.ico"))
    window.title("Campus Voice Helpdesk")
    window.geometry("410x155")
    status = tk.Label(window, text="Checking Ollama and indexing documents...\nFirst launch may take several minutes.", pady=18)
    status.pack()
    from concurrent.futures import ThreadPoolExecutor

    def prepare():
        ensure_models(False)
        import main
        if not main.index.items:
            main.index.build_from_folder(main.DOCS_DIR)
        if not main.index.items:
            raise RuntimeError("No searchable documents found in " + str(main.DOCS_DIR))
        return main

    window.protocol("WM_DELETE_WINDOW", lambda: None)
    with ThreadPoolExecutor(max_workers=1) as pool:
        ready = pool.submit(prepare)
        while not ready.done():
            window.update()
            time.sleep(0.05)
        main = ready.result()
    window.protocol("WM_DELETE_WINDOW", window.destroy)
    server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=8000,
                                          log_config=None, access_log=False))
    worker = threading.Thread(target=server.run, daemon=True)
    worker.start()
    for _ in range(100):
        if server.started:
            break
        if not worker.is_alive():
            raise RuntimeError("Cannot start the server. Check whether port 8000 is occupied.")
        time.sleep(0.1)
    if not server.started:
        raise RuntimeError("The local server did not start. Please retry.")
    status.config(text="Running locally with gemma3:4b\nClosing this control window stops the helpdesk.")
    tk.Button(window, text="Open helpdesk", command=open_app).pack()
    tk.Button(window, text="Stop helpdesk", command=window.destroy).pack()
    open_app()
    window.iconify()
    window.mainloop()
    server.should_exit = True
    worker.join(timeout=5)


if __name__ == "__main__":
    if "--install" in sys.argv:
        install()
    else:
        import traceback
        log = ROOT / "desktop.log"
        with log.open("w", encoding="utf-8") as stream:
            sys.stdout = sys.stderr = stream
            try:
                launch()
            except Exception as exc:
                traceback.print_exc()
                ctypes.windll.user32.MessageBoxW(0, f"{exc}\nSee {log}", "Campus Voice Helpdesk", 16)
