@echo off
chcp 65001 >nul
cd /d "%~dp0server"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo 第一次启动，正在安装依赖，要一两分钟……
  uv venv .venv --python 3.12 || goto fail
  uv pip install -p .venv -r requirements.txt || goto fail
)
".venv\Scripts\python.exe" start.py
goto end
:fail
echo 安装失败：需要先装好 uv（https://docs.astral.sh/uv/）和 Python 3.12。
:end
pause
