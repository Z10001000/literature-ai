@echo off
chcp 65001 >nul
echo =============================
echo  LiteratureTracker 启动器
echo =============================
echo.
echo 1. 安装后端依赖...
cd /d "%~dp0backend"
pip install -q -r requirements.txt 2>nul
echo 2. 启动后端服务 (端口 8000)...
start "LitTracker-Backend" /B uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
echo 3. 等待后端启动...
timeout /t 3 /nobreak >nul
echo.
echo =============================
echo  启动完成！
echo  前端: http://localhost:8000
echo  API文档: http://localhost:8000/docs
echo =============================
echo.
pause
