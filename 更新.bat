@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在拉取最新代码……
git pull --ff-only || goto fail
cd server
set PYTHONUTF8=1
if exist ".venv\Scripts\python.exe" uv pip install -p .venv -r requirements.txt || goto fail
echo.
echo 更新好了。正在运行的话，关掉启动窗口再双击“启动.bat”。
goto end
:fail
echo 更新没成功，看上面的提示。
:end
pause
