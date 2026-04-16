@echo off
chcp 65001 >nul
title JobFilter Web Server

cd /d "%~dp0"

echo ========================================
echo   JobFilter Web Server (生产模式)
echo ========================================
echo.

echo [1/4] 检查虚拟环境...
if not exist "venv\Scripts\python.exe" (
    echo 创建虚拟环境...
    python -m venv venv
    if errorlevel 1 (
        echo 错误: 创建虚拟环境失败
        pause
        exit /b 1
    )
)
echo [OK] 虚拟环境就绪

echo.
echo [2/4] 安装后端依赖...
call venv\Scripts\activate.bat
pip install -r requirements.txt -q
echo [OK] 后端依赖已安装

echo.
echo [3/4] 构建前端...
cd web-ui
call npm install --silent 2>nul
call npm run build 2>nul
cd ..
echo [OK] 前端构建完成

echo.
echo [4/4] 检查配置...
if not exist ".env" (
    copy .env.example .env >nul
    echo 已从 .env.example 创建 .env，请按需修改 SECRET_KEY 和管理员密码
)

echo.
echo ========================================
echo   访问地址: http://localhost:%SERVER_PORT%
echo   首次启动自动创建管理员账号
echo   默认账号见 .env 中 WEB_USERNAME/WEB_PASSWORD
echo ========================================
echo.
echo 服务器启动中... 按 Ctrl+C 停止
echo.

venv\Scripts\python.exe -m src.app 2>error.log

if errorlevel 1 (
    echo.
    echo 错误: 服务器启动失败
    echo 详情请查看 error.log
    echo.
    type error.log
    echo.
    pause
)
)
echo [OK] Virtual environment ready

echo.
echo [2/3] Installing Python dependencies...
call venv\Scripts\activate.bat
pip install -r requirements.txt -q
echo [OK] Dependencies installed

echo.
echo [3/3] Building frontend...
cd web-ui
call npm install --silent 2>nul
call npm run build 2>nul
cd ..
echo [OK] Frontend built

echo.
echo ========================================
echo   Backend: http://localhost:8000
echo   Default: admin / admin123
echo ========================================
echo.
echo Server starting... Press Ctrl+C to stop.
echo.

venv\Scripts\python.exe -m src.app 2>error.log

if errorlevel 1 (
    echo.
    echo ERROR: Server failed to start
    echo Check error.log for details
    echo.
    type error.log
    echo.
    pause
)
