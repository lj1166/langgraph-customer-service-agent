"""一键启动：起后端，等它能访问了自动打开浏览器；已经在跑就只打开浏览器。用法：python start.py（Windows 双击仓库根目录的“启动.bat”）"""
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser

HOST, PORT = "127.0.0.1", int(os.getenv("PORT", "18731"))
URL = f"http://{HOST}:{PORT}/"


def up():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, PORT)) == 0


def port_up(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, port)) == 0


def start_qdrant():
    """向量数据库 Qdrant：仓库根目录 vectordb/ 下有 qdrant 程序就把它作为独立服务拉起来（数据存 vectordb/storage，
    关掉本窗口它也接着跑）；已经在跑就不管。没有程序时后端照样能用，只是检索只看说法重合度。"""
    if port_up(6333):
        return
    root = os.path.join(os.path.dirname(os.getcwd()), "vectordb")
    exe = os.path.join(root, "qdrant.exe" if os.name == "nt" else "qdrant")
    if not os.path.exists(exe):
        print("提示：没找到向量数据库程序 vectordb/qdrant，检索先只用说法重合度。")
        return
    env = {**os.environ, "QDRANT__SERVICE__HOST": HOST, "QDRANT__STORAGE__STORAGE_PATH": os.path.join(root, "storage"),
           "QDRANT__STORAGE__SNAPSHOTS_PATH": os.path.join(root, "snapshots"), "QDRANT__TELEMETRY_DISABLED": "true"}
    log = open(os.path.join(root, "qdrant.log"), "ab")
    kw = {"creationflags": 0x00000008 | 0x00000200 | 0x08000000} if os.name == "nt" else {"start_new_session": True}
    subprocess.Popen([exe], cwd=root, env=env, stdout=log, stderr=log, stdin=subprocess.DEVNULL, **kw)
    for _ in range(40):
        if port_up(6333):
            print("向量数据库 Qdrant 已启动：http://127.0.0.1:6333/dashboard")
            return
        time.sleep(0.5)
    print("向量数据库没起来，看 vectordb/qdrant.log")


def open_when_ready():
    for _ in range(120):
        if up():
            if not os.getenv("NO_BROWSER"):   # 远程自测时不弹浏览器
                webbrowser.open(URL)
            return
        time.sleep(0.5)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.getcwd())
    start_qdrant()
    if up():
        print(f"已经在运行，直接打开 {URL}")
        webbrowser.open(URL)
        sys.exit(0)
    if not os.path.exists(".env"):
        print("提示：还没有 server/.env，没有模型密钥时用规则顶替，也能演示。要接真模型，把 .env.example 复制成 .env 填上 MODEL_API_KEY。")
    print(f"正在启动，好了会自动打开浏览器：{URL}\n关掉这个窗口就停止。")
    threading.Thread(target=open_when_ready, daemon=True).start()
    import uvicorn
    uvicorn.run("app:api", host=HOST, port=PORT, log_level="warning")
