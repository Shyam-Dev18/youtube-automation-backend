# YouTube Automation — React Frontend

A modern, dark-themed React dashboard to review, sanitize, and upload YouTube videos.
Built with **Vite + React + Tailwind CSS + Supabase Auth**.

---

## Local Development

### 1. Install dependencies

```bash
cd frontend
npm install
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

### 3. Make sure the backend is running

```bash
# From frontend/
../backend/scripts/start_all.sh
```

### 4. Start the frontend

```bash
npm run dev
# → http://localhost:5173
```

---

## Project Structure

```
src/
├── lib/
│   ├── api.js          Centralized axios client (auto-injects auth token)
│   ├── supabase.js     Supabase client for auth
│   └── settings.js     localStorage-backed settings helper
├── hooks/
│   ├── useVideos.js    Fetch video list by status
│   ├── useVideo.js     Single video mutations (save, sanitize, upload)
│   └── useAutoUpload.js Polling hook for auto-upload mode
├── components/
│   ├── Layout.jsx, StatusBadge.jsx, VideoCard.jsx
│   ├── Spinner.jsx, ErrorBanner.jsx, Pagination.jsx
└── pages/
    ├── Login.jsx        Auth gate (Supabase email/password)
    ├── Dashboard.jsx    Video grid with filters & search
    ├── VideoDetail.jsx  Metadata editor + upload control
    └── Settings.jsx     Auto-upload, default tags/desc
```

---

## Deploying to Vercel

1. Push repo to GitHub (`frontend/` included).
2. Create a new project on [vercel.com](https://vercel.com).
3. Set **Root Directory** to `frontend`.
4. Add **Environment Variables** in Vercel project settings:
   - `VITE_API_URL` → your Koyeb backend URL (e.g. `https://your-app.koyeb.app`)
   - `VITE_SUPABASE_URL` → Supabase project URL
   - `VITE_SUPABASE_ANON_KEY` → Supabase anon key
5. Deploy.

---

## Production Stack

| Layer       | Service               |
| ----------- | --------------------- |
| Frontend    | Vercel                |
| API         | Koyeb (FastAPI)       |
| Worker      | Koyeb (Celery)        |
| Database    | Supabase (PostgreSQL) |
| Auth        | Supabase Auth         |
| Cache/Queue | Upstash Redis         |
