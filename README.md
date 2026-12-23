# VELTRIX prototype (Phase 1 + 2)

## Run
Backend (terminal 1):
    cd backend && python -m venv .venv
    .venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8000
Frontend (terminal 2):
    cd frontend && npm install && npm run dev
Open http://localhost:5173 -> Projects -> Create project -> RTL Studio -> Run simulation.

## Icarus Verilog
Install (Windows: bleyer.org/icarus, Ubuntu: `sudo apt install iverilog`, macOS: `brew install icarus-verilog`). Restart the backend; Dashboard shows "found".

## Ollama
Install from ollama.com, run `ollama pull qwen2.5-coder:7b`, copy backend/.env.example to backend/.env, restart backend. AI Design then calls the real model.

## Production
Frontend: set VITE_API_URL to your deployed backend, `npm run build`, host `dist/` (Netlify/Vercel/Cloudflare Pages).
Backend: host FastAPI (Render/Fly), set VELTRIX_CORS_ORIGINS to the frontend URL. Note: hosted backends usually lack iverilog; use a Dockerfile that installs it.
Desktop: wrap `dist/` with Tauri later.
