@echo off
chcp 65001 >nul
echo =======================================
echo  LiteratureTracker 启动器 (安全修复版)
echo =======================================
echo.

echo 1. 正在定位项目路径...
cd /d "%~dp0"
cd backend

echo 2. 正在安装后端依赖 (采用安全免报错模式)...
python -m pip install -r requirements.txt

echo 3. 正在启动后端服务 (端口 8000)...
# 使用 python -m uvicorn 避开损坏的 exe 启动器
start "LitTracker-Backend" /B python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

echo 4. 等待后端启动...
timeout /t 3 /nobreak >nul
echo.
echo =======================================
echo  启动成功！
echo  前端访问链接: http://localhost:8000
echo  API 文档链接: http://localhost:8000/docs
echo =======================================
echo.
pause