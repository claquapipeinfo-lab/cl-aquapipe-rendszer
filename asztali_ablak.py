import os
import re
import sys
import json
import time
import socket
import threading
import subprocess
import urllib.request

os.chdir(os.path.dirname(os.path.abspath(__file__)))

def port_foglalt(port=8501):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0

def szinkron_hatterben():
    if os.path.exists("felho_szinkron.py"):
        try:
            import felho_szinkron as fs
            fs.felho_szinkronizacio()
        except Exception:
            pass

def mobil_es_alagut_hatterben():
    py_ut = sys.executable
    if not port_foglalt(8502):
        subprocess.Popen(
            [py_ut, "-m", "streamlit", "run", "mobil_app.py", "--server.port", "8502", "--server.headless", "true", "--server.enableStaticServing", "true", "--server.address", "0.0.0.0"],
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        )
    import shutil
    cf_exe = r"C:\Program Files (x86)\cloudflared\cloudflared.EXE"
    if not os.path.exists(cf_exe):
        return
    try:
        proc = subprocess.Popen(
            [cf_exe, "tunnel", "--url", "http://127.0.0.1:8502"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        )
        for sor in proc.stdout:
            m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", sor)
            if m:
                url = m.group(0)
                with open("mobil_link.txt", "w", encoding="utf-8") as fp:
                    fp.write(url)
                try:
                    import kozos_motor as km
                    sb = km.get_sb()
                    sb.storage.from_(km.BUCKET_NEV).upload("rendszer/mobil_link.json", json.dumps({"url": url, "frissitve": time.strftime("%Y.%m.%d. %H:%M")}).encode("utf-8"), {"x-upsert": "true"})
                except Exception:
                    pass
                break
    except Exception:
        pass

def ablak_megnyitasa():
    for _ in range(40):
        try:
            urllib.request.urlopen("http://localhost:8501", timeout=1)
            break
        except Exception:
            time.sleep(0.4)

    edge_utak = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
    ]
    edge = next((p for p in edge_utak if os.path.exists(p)), None)
    profil_mappa = os.path.join(os.getcwd(), "Edge_App_Profil")
    if edge:
        subprocess.Popen([
            edge,
            "--app=http://localhost:8501",
            f"--user-data-dir={profil_mappa}",
            "--window-size=1360,860",
            "--autoplay-policy=no-user-gesture-required"
        ])
    else:
        import webbrowser
        webbrowser.open("http://localhost:8501")

if __name__ == "__main__":
    threading.Thread(target=mobil_es_alagut_hatterben, daemon=True).start()
    if port_foglalt(8501):
        ablak_megnyitasa()
        time.sleep(6)
        sys.exit(0)

    threading.Thread(target=szinkron_hatterben, daemon=True).start()
    py_ut = sys.executable
    subprocess.Popen(
        [py_ut, "-m", "streamlit", "run", "app.py", "--server.port", "8501", "--server.headless", "true", "--server.enableStaticServing", "true"],
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    )
    ablak_megnyitasa()
    time.sleep(6)
