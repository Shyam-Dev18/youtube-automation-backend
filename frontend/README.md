# Frontend Application Documentation

React-based operator control panel for video lifecycle orchestration.

## Purpose

Provide a secure, responsive interface for:

- Authentication and authorization via Supabase
- Video record creation, review, and metadata editing
- Metadata enhancement selection (sanitize or Gemini rewrite)
- Asynchronous job dispatch and status monitoring
- Graceful error handling and failure recovery prompts

## Technical Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Build | Vite | Fast module bundling and HMR dev experience |
| Runtime | React 19 | Component composition and state management |
| Routing | React Router v6 | Client-side page navigation |
| API Client | Axios | HTTP with JWT interceptor |
| Auth | Supabase JS | JWT token lifecycle and auth UI |
| Styling | Tailwind CSS | Utility-first CSS for consistent design |

## Architecture

### State Management

**Component-Level State**: React hooks (useState) for form data, loading states, and UI toggles.

**Data Fetching**: Custom hooks (useVideos, useVideo) encapsulate API contracts and optimistic updates.

**Persistent Settings**: localStorage-backed helper (lib/settings.js) for operator preferences (auto-upload mode, default tags, etc.).

### Key Hooks

| Hook | Responsibility |
|------|-----------------|
| useVideos | Fetch and filter video list; manage pagination |
| useVideo | Single video mutations; optimistic UI updates |
| useAutoUpload | Poll for in-progress uploads; auto-trigger mode |

### API Integration

**Client** (`lib/api.js`):
- Axios instance with automatic JWT injection
- Error normalization for consistent UI error handling
- Retry logic for transient failures

**Contracts**:
- All requests include `Authorization: Bearer <token>` header
- Backend returns 403 if user token expired
- UI redirects to login on 401

### Pages

| Route | Component | Purpose |
|-------|-----------|---------|
| `/login` | Login.jsx | Supabase email/password entry |
| `/dashboard` | Dashboard.jsx | Video queue grid, status filtering |
| `/video/:id` | VideoDetail.jsx | Metadata editor, upload control, telemetry |
| `/settings` | Settings.jsx | Auto-upload toggle, default metadata |

### Layout & Components

**Layout.jsx**: Sidebar navigation, authenticated header, consistent spacing.

**VideoCard.jsx**: Compact video record summary with status badge and error indicator.

**StatusBadge.jsx**: Visual indicator for record state (pending, uploading, uploaded, failed, cancelled).

**Spinner, ErrorBanner**: Reusable feedback components.

## Setup & Development

### Prerequisites

- Node 18+
- Supabase project with auth configured
- Backend running at `VITE_API_URL`

### Local Setup

```bash
npm install

cp .env.example .env
# Edit .env:
# VITE_API_URL=http://localhost:8000
# VITE_SUPABASE_URL=https://your-project.supabase.co
# VITE_SUPABASE_ANON_KEY=<your-anon-key>

npm run dev
# http://localhost:5173
```

### Build & Testing

```bash
# Production build
npm run build
# Output in dist/

# Preview production build locally
npm run preview
```

## Deployment

### Vercel (Recommended)

1. Connect GitHub repository to Vercel
2. Set root directory: `frontend`
3. Build command: `npm run build`
4. Output directory: `dist`
5. Environment variables:
   - `VITE_API_URL` → deployed backend URL
   - `VITE_SUPABASE_URL` → Supabase project URL
   - `VITE_SUPABASE_ANON_KEY` → anon key
6. Deploy

### Alternative Hosts

- **Netlify**: Same env vars, select `dist` as publish directory
- **CloudFlare Pages**: Same build/output config
- **S3 + CloudFront**: Manual build (npm run build) + upload dist/ folder

## UX Behavior & Constraints

### Authenticated Routes

All routes except `/login` redirect to login if user is not authenticated.

### Video Editing

- **Metadata locked for uploaded videos**: Title, description, tags are read-only.
- **Sanitize/Rewrite hidden for uploaded videos**: These operations only apply to pending records.
- **Delete only for non-terminal states**: Uploading and uploaded records cannot be deleted.

**Rationale**: Prevent accidental mutation of published records.

### Asynchronous Job Status

- **Uploading state**: Refresh button checks current status; Cancel button marks job as cancelled.
- **Failed state**: Retry button resets record to ready_to_upload, re-enqueueing work.
- **Cancelled state**: Retry button same behavior.

### Polling

During upload, frontend polls backend every 5 seconds to reflect status changes. Polling stops when status reaches terminal state (uploaded, failed, cancelled) or timeout.

### Error Handling

- API errors with user-facing messages appear in ErrorBanner at top of detail view.
- Form validation errors appear inline near affected fields.
- Network errors trigger automatic retry with exponential backoff.

## Performance Optimization

### Code Splitting

Vite automatically chunks route components; lazy loading occurs at page transition.

### Asset Optimization

- Tailwind CSS tree-shakes unused utilities during build.
- Images and videos not hosted on frontend; links to external CDNs or Drive.

### API Call Patterns

- Video list: Fetches only pending/uploading records by default; on-demand toggle loads uploaded records.
- Video detail: Single fetch on mount; refresh button for manual update.

## Security

### Token Management

- Supabase JS client handles token refresh automatically.
- Axios interceptor appends token to every API request.
- No tokens stored in localStorage; Supabase uses session-based cookies + URL params.

### Input Validation

- Metadata fields validated server-side only; client-side hints for UX.
- No executable code or scripts injected into user inputs.

### CORS

- Backend whitelist frontend domain.
- In production, ensure frontend URL is registered with Supabase console.

## Development Workflow

### Adding a New Page

1. Create component in `pages/`.
2. Add route to `App.jsx` (React Router).
3. Add navigation link in `Layout.jsx`.
4. Use `useVideo()` or `useVideos()` for data.

### Adding an API Endpoint

1. Define function in `lib/api.js`.
2. Call from hook (e.g., `useVideo.js`).
3. Handle loading/error states in component.
4. Display feedback via toast or ErrorBanner.

### Styling

- Use Tailwind utility classes; avoid custom CSS when possible.
- Dark theme is primary (dark slate background with indigo accents).
- Consistent spacing: 8px base unit (p-1 = 0.25rem = 4px, p-2 = 0.5rem = 8px).

## Troubleshooting

### "Invalid credentials" at login

- Verify Supabase project is active and auth enabled
- Confirm VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY are correct
- Check Supabase auth settings for allowed methods (email/password)

### "Cannot reach backend" errors

- Verify backend is running at VITE_API_URL
- Check browser console for 404 or CORS errors
- Ensure backend has frontend domain in CORS whitelist

### Videos not appearing

- Check VideoList hook for correct status filter
- Monitor browser Network tab to see GET /api/videos response
- If empty, seed database via backend script

### Upload stuck in uploading state

- Check backend logs for worker errors
- Verify Google OAuth token is valid
- Try Cancel button to reset state

## Deployment Checklist

- [ ] Environment variables set in deployment platform
- [ ] Backend URL points to deployed API (HTTPS)
- [ ] Supabase auth URLs include frontend domain
- [ ] Production build tested locally (npm run preview)
- [ ] Bundle size analyzed (npm run build traces warnings)
- [ ] Error reporting configured (e.g., Sentry)
- [ ] Analytics configured (optional)
- [ ] SSL certificate valid
- [ ] CORS headers verified on backend
