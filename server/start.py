"""一键启动：起后端，等它能访问了自动打开浏览器；已经在跑就只打开浏览器。用法：python start.py（Windows 双击仓库根目录的“启动.bat”）"""
import os
import socket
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
