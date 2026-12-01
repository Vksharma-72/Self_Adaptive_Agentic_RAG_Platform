# Deployment Guide — Self+Web RAG Platform

## Overview
This guide walks through deploying the full Self+Web RAG platform to Render (backend) and Vercel (frontend). Follow the steps in order.

---

## 1. Deploy the Backend (Render)

1. **Push code to GitHub**
   - Push the entire repository to a GitHub repository.

2. **Create a new Web Service on Render**
   - Go to [render.com](https://render.com) and sign in.
   - Click **New Site** → **Connect repository** → select your GitHub repo.
   - Click **Create new service**.
   - Configure the service:
     - **Name**: `self-rag-backend` (or your preferred name)
     - **Environment**: `Python`
     - **Build Command**: `pip install -r requirements.txt`
     - **Start Command**: `python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT}`
     - **Dockerfile**: Since we provide a Dockerfile, select **Docker** as the build type.
       - **Dockerfile path**: `./backend/Dockerfile` (relative to repo root)
     - **Port**: Leave blank (the Dockerfile uses `${PORT}` env var).

3. **Set Environment Variables**
   In the Render dashboard, go to **Environment** and add the following vars (copy names from `backend/render.yaml`, do **not** set values — Render can also read them from the `.env` file):
   - `QDRANT_URL`
   - `QDRANT_API_KEY`
   - `GOOGLE_API_KEY`
   - `PORTKEY_API_KEY`
   - `PORTKEY_VIRTUAL_KEY`
   - `LANGSMITH_API_KEY`
   - `LANGSMITH_PROJECT`
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `SUPABASE_JWT_SECRET`
   - `SUPABASE_JWKS_URL`
   - `ALLOWED_ORIGINS` (e.g., `https://your-vercel-app.vercel.app`)
   - `MAX_UPLOAD_MB` (e.g., `5`)
   - `MAX_PAGES` (e.g., `50`)
   - `MAX_DOCS_PER_USER` (e.g., `5`)
   - `EMBEDDING_MODEL` (e.g., `gemini-embedding-001`)
   - `EMBEDDING_DIM` (e.g., `768`)
   - `FLASHRANK_CACHE_DIR` (e.g., `/tmp/flashrank`)

4. **Deploy**
   - Click **Create Web Service**.
   - Wait for the build to complete (≈ 2–3 minutes).
   - Note the **Backend URL** (e.g., `https://self-rag-backend.onrender.com`).

5. **Test the health endpoint**
   - Visit `https://self-rag-backend.onrender.com/health` — should return `{"status":"ok"}`.

---

## 2. Deploy the Frontend (Vercel)

1. **Push the frontend repo**
   - If not already pushed, push the `frontend/` directory to a GitHub repo (or use the same repo with a `/frontend` path).

2. **Import on Vercel**
   - Go to [vercel.com](https://vercel.com) and click **Add New → Project**.
   - Import the frontend repository.
   - Vercel will automatically detect `vercel.json` in the root.

3. **Set Environment Variable**
   - In the Vercel project settings, go to **Environment Variables**.
   - Add:
     - `VITE_API_URL`: `https://<backend-service>.onrender.com` (replace with your Render backend URL from step 4 above).

4. **Deploy**
   - Click **Deploy**.
   - Vercel will build the frontend and provide a URL (e.g., `https://self-rag-frontend.vercel.app`).

5. **Test the flow**
   - Open the Vercel URL.
   - Sign up / sign in with Supabase.
   - Upload a PDF/TXT/DOCX document.
   - Ask a question — the answer should include sources (filename + page).
   - Restrict to one document in the sidebar and verify the answer only uses that document.
   - Delete the document and confirm the answer no longer uses it.

---

## 3. Configure Supabase Authentication

1. Go to your Supabase project dashboard → **Authentication → URL Configuration**.
2. Add the following:
   - **Site URL**: `https://<your-vercel-app>.vercel.app`
   - **Redirect URLs**:
     - `https://<your-vercel-app>.vercel.app/auth/callback`
     - `https://<your-vercel-app>.vercel.app/` (optional)
3. Also add the Render URL as an allowed origin if needed for direct API access:
   - `https://<your-backend>.render.com`

---

## 4. Set Up Keepalive (GitHub Actions)

1. Go to your GitHub repo → **Settings → Secrets and variables → Actions → Secrets**.
2. Add a secret named `BACKEND_URL` with the value `https://<your-backend>.onrender.com`.
3. The keepalive workflow (`.github/workflows/keepalive.yml`) is already included in the repo and will ping `/health` every 3 days plus a manual trigger.

---

## Summary of Click-by-Click Order

| Step | Action |
|------|--------|
| 1 | Push code to GitHub |
| 2 | Create Render web service (Docker, set env vars) |
| 3 | Note backend URL |
| 4 | Create Vercel project, set `VITE_API_URL` |
| 4 | Deploy frontend |
| 5 | Copy frontend URL |
| 6 | Set `ALLOWED_ORIGINS` on Render (frontend URL) |
| 7 | Configure Supabase URL + redirect URLs |
| 8 | Add `BACKEND_URL` GitHub secret for keepalive |
| 9 | Test end-to-end: sign up, upload, ask, restrict, delete |

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Health check fails | Verify Docker image builds; check `PORT` env var on Render |
| CORS errors | Ensure `ALLOWED_ORIGINS` includes the Vercel URL |
| Supabase auth fails | Verify Supabase URL config and redirect URLs |
| 401 on /query | Verify Supabase JWT is valid and user is signed in |
| Document upload stalls | Check `MAX_UPLOAD_MB` and file type (PDF/TXT/DOCX only) |
