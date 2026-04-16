@echo off
chcp 65001 >nul
echo ========================================
echo   JobFilter Web - 开发模式
echo ========================================
echo.

echo [1/2] 启动后端 (http://localhost:8000)...
start "JobFilter Backend" cmd /k "uvicorn src.app:app --reload --port 8000"

timeout /t 3 /nobreak >nul

echo [2/2] 启动前端开发服务器 (http://localhost:5173)...
cd web-ui
start "JobFilter Frontend" cmd /k "npm run dev"
cd ..

echo.
echo ========================================
echo   后端 API: http://localhost:8000
echo   前端开发: http://localhost:5173
echo   API 文档: http://localhost:8000/docs
echo ========================================
echo.
echo 按任意键停止服务...
pause >nul
