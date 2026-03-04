ngrok quick start for demo

1. Install ngrok: https://ngrok.com/download and add to PATH.
2. (Optional) Authenticate: `ngrok authtoken <YOUR_TOKEN>`
3. Start your backend and frontend locally:

```powershell
# Backend (example)
cd "C:/gpp tasks/Build a Real-Time Streaming RAG Application with FastAPI/backend"
python -m uvicorn app.main:app --port 8000

# Frontend (example)
cd "C:/gpp tasks/Build a Real-Time Streaming RAG Application with FastAPI/frontend"
npm run dev
```

4. Run the helper script:

```powershell
cd "C:/gpp tasks/Build a Real-Time Streaming RAG Application with FastAPI/deploy/ngrok"
.\run_ngrok.ps1
```

5. The script prints public URLs. Use those to test or record a remote demo.
