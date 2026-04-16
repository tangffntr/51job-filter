@echo off
chcp 65001 >nul
echo ========================================
echo   JobFilter Web - 开发模式
echo ========================================
echo.

cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo 未检测到虚拟环境，请先运行 start.bat
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

echo [1/3] 安装后端依赖...
pip install -r requirements.txt -q
echo [OK]

echo.
echo [2/3] 启动后端 (http://localhost:8000)...
start "JobFilter Backend" cmd /k "venv\Scripts\python.exe -m uvicorn src.app:app --reload --port 8000"

timeout /t 3 /nobreak >nul

echo [3/3] 启动前端开发服务器 (http://localhost:5173)...
cd web-ui
call npm install --silent 2>nul
start "JobFilter Frontend" cmd /k "npm run dev"
cd ..

echo.
echo ========================================
echo   后端 API:  http://localhost:8000
echo   前端开发:  http://localhost:5173
echo   API 文档:  http://localhost:8000/docs
echo   管理员账号: 见 .env 配置
echo ========================================
echo.
echo 关闭此窗口将停止所有服务
echo.
echo 按任意键停止服务...
pause >nul

taskkill /fi "WINDOWTITLE eq JobFilter Frontend*" /f >nul 2>&1
taskkill /fi "WINDOWTITLE eq JobFilter Backend*" /f >nul 2>&1
