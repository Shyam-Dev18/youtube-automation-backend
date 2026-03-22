# Frontend Application Guide

React-based operations dashboard for managing an AI-assisted YouTube publishing pipeline.

## Purpose

This frontend is an authenticated control plane for:

- ingesting new video records
- reviewing and editing metadata
- applying sanitization and AI rewrite operations
- dispatching uploads and monitoring status
- retrying failed jobs and cancelling in-flight jobs

The interface is designed for operational reliability, not only visual presentation.

## Technology Stack

- React 19
- Vite 8
- React Router
- Supabase JS auth client
- Axios API client with token interceptor
- Tailwind-style utility CSS

## Functional Highlights

- secure login flow with Supabase Auth
- queue-first dashboard with status filtering
- on-demand inclusion of uploaded records for performance
- detailed per-video editor and telemetry panel
- guardrails that disable edit actions for already uploaded videos
- contextual controls for retry and cancellation

## Environment Configuration

Create frontend .env from example:

```bash
cp .env.example .env
```

Required values:

```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
```

Guidelines:

- use anon key only on frontend
- never place service-role keys in client env
- ensure VITE_API_URL targets deployed backend URL in production

## Local Development

```bash
cd frontend
npm install
npm run dev
```

Default local URL: http://localhost:5173

Backend must be active at VITE_API_URL.

## Build and Verification

```bash
npm run build
npm run preview
```

Use this before deployment to validate production bundle behavior.

## Source Layout

```
src/
├── lib/
│   ├── api.js            # Axios client + auth header injection
│   ├── supabase.js       # Supabase browser client
│   └── settings.js       # local settings and persistence helpers
├── hooks/
│   ├── useVideos.js      # collection queries and filters
│   ├── useVideo.js       # single video actions and optimistic updates
│   └── useAutoUpload.js  # polling and auto-upload orchestration
├── components/
│   ├── Layout.jsx
│   ├── VideoCard.jsx
│   ├── StatusBadge.jsx
│   ├── Pagination.jsx
│   ├── Spinner.jsx
│   └── ErrorBanner.jsx
└── pages/
    ├── Login.jsx
    ├── Dashboard.jsx
    ├── VideoDetail.jsx
    └── Settings.jsx
```

## Integration Contracts

Frontend consumes backend APIs under /api:

- /api/videos
- /api/metadata
- /api/upload

Auth model:

- user signs in via Supabase
- access token is attached to each API call
- backend validates token before route execution

## UX Behavior of Critical States

- uploaded videos are locked from metadata editing
- uploading videos expose refresh/cancel controls
- failed and cancelled videos expose retry controls
- delete action is hidden for uploading/uploaded records

These constraints prevent accidental mutation of terminal records.

## Deployment

Recommended host options:

- Vercel
- Netlify
- Cloudflare Pages

### Vercel Reference Setup

1. Import repository.
2. Set root directory to frontend.
3. Build command: npm run build
4. Output directory: dist
5. Set env variables:
   - VITE_API_URL
   - VITE_SUPABASE_URL
   - VITE_SUPABASE_ANON_KEY

## Production Readiness Notes

- avoid hardcoding environment-specific URLs
- validate CORS on backend for deployed frontend domain
- monitor client error rates for quota-related API failures
- keep UI controls explicit for long-running background jobs

## Recruiter-Facing Engineering Value

- demonstrates full-stack integration across auth, queueing, AI, and media APIs
- shows state-aware UX for asynchronous distributed workflows
- includes production-oriented failure handling and control ergonomics
- built as a modular frontend with composable hooks and API contracts
