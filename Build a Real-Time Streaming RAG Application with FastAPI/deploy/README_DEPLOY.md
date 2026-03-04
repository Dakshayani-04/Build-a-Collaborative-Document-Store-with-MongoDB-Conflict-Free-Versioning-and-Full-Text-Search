Deployment options and quick commands

This folder contains helper files and instructions to deploy or expose the project for a live demo.

Options provided:

- Heroku/Render-friendly manifests (Procfile + Dockerfile) to deploy backend + worker.
- ngrok PowerShell helper to expose local frontend and backend with public URLs for an immediate demo.

Heroku (quick)

1. If you prefer Heroku (Git-based deploy):

```bash
# from repo root
git add deploy/heroku/Procfile deploy/heroku/Dockerfile
git commit -m "chore(deploy): add heroku procfile and Dockerfile"
git push heroku main
```

2. Heroku will use the `Procfile` to run a `web` (FastAPI) and `worker` process. Configure required env vars in Heroku Settings (OPENAI_API_KEY, REDIS_URL, etc.).

Render / Other Docker hosts

- You can deploy the same `deploy/heroku/Dockerfile` to Render, Docker Hub, or any container host. Set the startup command to: `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000` for the web service, and `python backend/worker/ingestion_worker.py` for the worker service.

ngrok (fast local demo)

1. Start the backend and frontend locally (example):

```powershell
# Start backend
cd "C:/gpp tasks/Build a Real-Time Streaming RAG Application with FastAPI/backend"
python -m uvicorn app.main:app --reload --port 8000

# Start frontend (separate shell)
cd "C:/gpp tasks/Build a Real-Time Streaming RAG Application with FastAPI/frontend"
npm run dev
```

2. Run the helper script to start ngrok tunnels and print public URLs:

```powershell
cd "C:/gpp tasks/Build a-Real-Time-Streaming-RAG-Application-with-FastAPI/deploy/ngrok"
.\\run_ngrok.ps1
```

Notes

- Replace `OPENAI_API_KEY` and other env vars with your real keys before deploying.
- Keep secrets out of the repository.
