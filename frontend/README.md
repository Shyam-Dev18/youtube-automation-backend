# Frontend Application

React control panel for managing the video queue and interacting with the backend API.

This frontend is optional. The backend works fully without it.

## Purpose

- Authenticate operators (Supabase session mode) or run in backend API key mode.
- Create and edit video records.
- Trigger metadata sanitize/rewrite actions.
- Trigger, cancel, and retry uploads.
- Manage backend runtime settings from UI.

## Tech Stack

- React 19
- Vite
- React Router
- Axios
- Supabase JS
- Tailwind CSS

## Backend Dependency

The frontend expects a reachable backend URL via environment variable:

- VITE_API_URL

The backend contract uses normalized success/error envelopes. The frontend API client unwraps this envelope and normalizes errors for UI use.

## Authentication Modes

### Mode 1: Supabase Session (default)

- User signs in on login page.
- Access token is attached to API requests.

### Mode 2: Backend API Key Mode

- Set VITE_BACKEND_API_KEY in env, or
- Enter API key in login screen to store as runtime key.

This mode is useful for private internal dashboards without user auth flows.

## Setup (Local)

### Prerequisites

- Node.js 18+
- Running backend API

### Install and Run

```bash
npm install
cp .env.example .env
npm run dev
```

Default local URL:

- http://127.0.0.1:5173

## Environment Variables

From .env.example:

- VITE_API_URL=http://localhost:8000
- VITE_SUPABASE_URL=https://your-project.supabase.co
- VITE_SUPABASE_ANON_KEY=your-supabase-anon-key
- VITE_BACKEND_API_KEY= (optional)

For production, set these in your hosting platform environment.

## Key Functional Areas

### Dashboard

- Status-based queue view
- Search and pagination
- Create new video records

### Video Detail

- Metadata edit (title/description/tags)
- Sanitize and rewrite operations
- Upload action controls (trigger/cancel/retry)

### Settings

- Auto-upload toggle and interval
- Privacy default
- Extra tags and description defaults
- Sync with backend settings API

## Auto-Upload Behavior

The frontend auto-upload runner:

- polls queue on interval,
- processes pending items,
- triggers upload when conditions are met,
- retries safely with cooldown safeguards.

The runner now minimizes request volume by:

- using a single queue fetch per cycle,
- syncing remote settings with caching,
- avoiding settings update event loops.

## Build and Quality

Lint:

```bash
npm run lint
```

Production build:

```bash
npm run build
```

Preview build:

```bash
npm run preview
```

## Deployment

Recommended static hosting:

- Vercel
- Netlify
- Cloudflare Pages

Typical config:

- Build command: npm run build
- Output directory: dist
- Root directory: frontend

Set production env values:

- VITE_API_URL -> deployed backend API URL
- VITE_SUPABASE_URL -> Supabase project URL (if session mode)
- VITE_SUPABASE_ANON_KEY -> Supabase anon key (if session mode)
- VITE_BACKEND_API_KEY -> optional fixed backend key mode

## Troubleshooting

1. UI loads but no data:
- verify VITE_API_URL
- verify backend CORS allows frontend origin
- verify auth mode and credentials

2. Upload actions do nothing:
- verify backend worker is running
- verify Redis connectivity in backend
- inspect backend and worker logs

3. rewrite failures:
- check backend Gemini key and quota

4. slow initial page load:
- check backend health/readiness
- confirm no repeated auth failures in browser network panel

## Notes for API-Only Deployments

If your organization uses a separate custom frontend/client, this app is optional.

You can deploy only backend services and keep this frontend as a reference operator console for internal use or diagnostics.
