# LiteratureTracker - AI Academic Literature Platform

AI-powered academic literature search, analysis, and management system.

## Features
- **Multi-source search**: CrossRef, PubMed, OpenAlex
- **AI analysis**: DeepSeek-powered paper analysis and translation
- **Paper library**: SQLite-backed paper management with workspaces
- **Journal IF database**: Built-in impact factor lookup for 100+ journals
- **Network graph**: Visualize paper relationships by AI tags
- **Export**: RIS and BibTeX export for reference managers
- **Web deployment ready**: Deploy backend on Render, frontend on Vercel

## Architecture
```
LiteratureTracker/
├── backend/
│   └── app/
│       ├── main.py           # FastAPI entry point
│       ├── api/              # API routers (search, analyze, library)
│       ├── core/             # Config, database
│       ├── services/         # Search services, AI service
│       └── models/           # Pydantic models
├── frontend/
│   ├── index.html
│   ├── app.js
│   └── style.css
├── start.bat / start.ps1     # Local development launchers
├── render.yaml               # Render deployment config
└── README.md
```

## Quick Start (Local)

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://localhost:8000/docs for API documentation, or http://localhost:8000 for the frontend.

---

## Deployment (上线 3 个关键点)

### ❗ 关键点1: 启动命令路径

main.py 在 `backend/app/main.py`，所以所有启动命令**必须**是：
```
uvicorn app.main:app --host 0.0.0.0 --port 10000
```
并在运行前 `cd backend`（render.yaml 已内置 `cd backend &&`）。

> 写成 `uvicorn main:app` → **一定会启动失败**

### ❗ 关键点2: render.yaml 确认

`render.yaml` 已经配置正确：
```yaml
services:
  - type: web
    name: literature-tracker
    env: python
    buildCommand: pip install -r backend/requirements.txt
    startCommand: cd backend && uvicorn app.main:app --host 0.0.0.0 --port 10000
    healthCheckPath: /
```

> `backend/requirements.txt` 路径相对于 repo 根目录，不要去掉 `backend/` 前缀

### ❗ 关键点3: 前端 API 地址

`frontend/app.js` 中 API 地址默认使用 `window.location.origin`（同域部署时自动适配）。

**前后端分离部署（Vercel + Render）时：**
打开 `frontend/app.js`，找到第 7 行附近：
```js
const API_CONFIG_URL = "";   // ← 改为你的 Render URL
```
改成：
```js
const API_CONFIG_URL = "https://your-app.onrender.com";
```

> 常见错误：写 `localhost` ❌ / 忘记改 ❌ / `http` 写成 `https` 但实际不支持 ❌

---

### 上线步骤

#### 1. 上传 GitHub
```bash
git init
git add .
git commit -m "init"
git remote add origin https://github.com/your-username/literature-tracker.git
git push -u origin main
```

#### 2. 部署后端 (Render)
1. 打开 https://render.com
2. New → Web Service → 选择你的 repo
3. render.yaml 会自动被识别，无需手动配置
4. 设置环境变量 `DEEPSEEK_API_KEY`（可选）
5. Deploy（等待 2-5 分钟）
6. 获得 URL: `https://your-app.onrender.com`

#### 3. 部署前端 (Vercel) — 仅分离部署时需要
1. 打开 https://vercel.com
2. Import Project → 选择 `frontend/` 目录
3. 修改 `app.js` 中的 `API_CONFIG_URL` 为 Render URL
4. Deploy
5. 获得 URL: `https://your-app.vercel.app`

### 本地开发
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
# 打开 http://localhost:8000
```
或双击 `start.bat` / `start.ps1` 一键启动。

## Environment Variables
| Variable | Default | Description |
|----------|---------|-------------|
| `DEEPSEEK_API_KEY` | `""` | DeepSeek API key for AI features |
| `HOST` | `0.0.0.0` | Server host |
| `PORT` | `8000` | Server port |

## Tech Stack
- **Backend**: FastAPI, SQLite, httpx
- **Frontend**: Vanilla JS, CSS, SVG
- **AI**: DeepSeek API
- **Deployment**: Render, Vercel

## License
MIT
