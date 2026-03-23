# Auto-Upload Workflow Guide

## Overview

The **Auto-Upload** feature automatically processes and uploads videos to YouTube as soon as they're created or added to the queue. It eliminates manual intervention by automating the entire workflow.

## How It Works

### Step 1: Enable Auto-Upload

Go to **Settings** → Toggle **Auto-Upload Mode**

### Step 2: Configure Metadata (Optional)

- **Default Extra Tags**: Comma-separated tags appended to every video
- **Default Extra Description**: Text appended to every video description
- **Poll Interval**: How often to check for new videos (5 minutes default)

### Step 3: Create or Add Video

Once a video appears in the database (in `pending_review` status), the auto-upload system will automatically:

```
New Video Created
       ↓
Poll Detects pending_review Video
       ↓
Step 1: Sanitize Metadata
   - Remove special characters
   - Validate titles/descriptions
   - Append default tags and description
       ↓
Step 2: Rewrite with Gemini AI (Optional)
   - Improve descriptions
   - Enhance metadata
   - [Falls back to sanitized data if unavailable]
       ↓
Step 3: Trigger Upload
   - Dispatches Celery task
   - Downloads from Google Drive
   - Uploads to YouTube
       ↓
Complete: Video on YouTube
```

## Polling Behavior

- **Check Interval**: Runs every 5 minutes (configurable in Settings)
- **Check Scope**: Looks for both:
  - `pending_review` videos (newly created)
  - `ready_to_upload` videos (manually set or from failed retries)
- **Session Tracking**: Each video processed only once per session
- **Error Handling**:
  - If Gemini rewrite fails → Uses sanitized metadata instead
  - If metadata update fails → Still attempts upload with original metadata
  - If upload fails → Video returns to `pending_review` for retry next cycle

## Polling Interval Settings

| Value                 | Use Case                               |
| --------------------- | -------------------------------------- |
| 60 seconds            | Very active channel (vid every minute) |
| 300 seconds (default) | Normal workflow (few videos/day)       |
| 600 seconds           | Batch uploads overnight                |
| 1800 seconds          | Infrequent uploads                     |
| 3600 seconds          | Manual uploads only                    |

## Processing Flow Details

### Metadata Sanitization

- Removes URLs and special characters
- Validates length requirements
- Appends default tags: `[defaultExtraTags]` split by commas
- Appends default description: `{defaultExtraDescription}` as-is

### Gemini AI Rewrite (Optional)

- Improves titles and descriptions
- Enhances SEO value
- **Graceful Fallback**: If unavailable (no API key, rate limit, etc.), uses sanitized metadata instead
- Does NOT block uploads

### Upload Initiation

- Creates Celery task for background processing
- Downloads video from Google Drive
- Uploads to YouTube
- Sets `status=uploads` and displays progress
- Updates `youtube_video_id` on completion

## Status Transitions

```
pending_review
     ↓
[Auto-Process: Sanitize + Rewrite]
     ↓
[Auto-Upload: trigger Celery task]
     ↓
uploading (Celery worker processing)
     ↓
uploaded (Success!)
  OR
failed (Enable retry from dashboard)
```

## Error Recovery

### If Gemini Rewrite Fails

- ✅ Uses sanitized + appended metadata instead
- ✅ Upload proceeds normally
- ✅ User gets notification (if configured)

### If Metadata Update Fails

- ✅ Uses original or sanitized metadata
- ✅ Upload proceeds with available metadata
- ✅ User can edit metadata later on the video detail page

### If Upload Fails

- ❌ Video returns to `pending_review`
- ❌ Will retry on next poll cycle
- ❌ Check error message in "Last Error" field
- ✅ Manual retry available via "Retry Upload" button

## Example Workflows

### Workflow 1: Simple Auto-Upload (YouTube-Ready Video)

```
1. User adds video via "+ Add Video To Queue"
2. Fills in title, description, tags
3. Auto-upload detects it in pending_review
4. Sanitizes → Gemini rewrites → Uploads
5. Video appears on YouTube in ~5-10 min
```

### Workflow 2: Batch Upload (Archive)

```
1. User imports 50 videos via script
2. All appear in pending_review status
3. Auto-upload processes them in batches
4. ~5 min interval = next video checks for waiting uploads
5. Staggered uploads prevent YouTube rate limits
```

### Workflow 3: Retry Failed Upload

```
1. Upload fails (Gemini unavailable, drive error, etc.)
2. Video marked failed with error message
3. Issues resolved (enable Gemini, file fixed, etc.)
4. Click "Retry Upload" button
5. Resets to pending_review
6. Next poll cycle auto-processes + uploads
```

## Disabling Auto-Upload

Simply toggle off in Settings:

- ✅ Stops polling immediately
- ✅ No more API calls
- ✅ Can still manually upload from dashboard

## Performance

- **API calls**: 1 request every 5 minutes (when enabled)
- **Bandwidth**: ~1KB per poll (just checks for new videos)
- **Downtime**: Negligible (async polling, non-blocking)
- **Database**: Efficient indexed queries by status

## Best Practices

1. **Set Appropriate Poll Interval**
   - Don't set too low (wastes resources)
   - Default 5 minutes is optimal

2. **Configure Default Metadata**
   - Add channel branding
   - Include call-to-action
   - Add relevant tags for searchability

3. **Monitor First Upload**
   - Watch for Gemini rewrite errors
   - Check if metadata looks right
   - Verify YouTube upload succeeded

4. **Manual Editing Still Available**
   - Click video in dashboard
   - Edit title, description, tags
   - Can still trigger/cancel uploads manually

## Troubleshooting

**Q: Auto-upload not triggering?**

- A: Check if enabled in Settings
- A: Check dashboard for pending_review videos
- A: Look for error messages in video details

**Q: Why did upload fail?**

- A: Check Google Drive file accessibility
- A: Check YouTube API quota
- A: Check error message in video details

**Q: Metadata looks wrong?**

- A: Check default extra tags/description in Settings
- A: Edit manually in video detail page
- A: Retry upload with corrected metadata

**Q: Can I disable auto-rewrite?**

- A: Not directly, but Gemini errors are handled gracefully
- A: Simply leave default description empty to minimize changes
