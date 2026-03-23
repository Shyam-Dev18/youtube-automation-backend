import { useEffect, useRef } from "react";
import toast from "react-hot-toast";
import {
  fetchVideos,
  updateVideo,
  triggerUpload,
  sanitizeMetadata,
  rewriteMetadata,
} from "../lib/api";
import { getSettings, SETTINGS_UPDATED_EVENT } from "../lib/settings";

export function useAutoUpload() {
  const intervalRef = useRef(null);
  const processedVideosRef = useRef(new Set());

  const run = async () => {
    const settings = getSettings();
    if (!settings.autoUploadEnabled) return;

    try {
      // Fetch newly created and ready-to-upload videos
      const pendingVideos = await fetchVideos("pending_review");
      const readyVideos = await fetchVideos("ready_to_upload");

      const allVideos = [
        ...(Array.isArray(pendingVideos) ? pendingVideos : []),
        ...(Array.isArray(readyVideos) ? readyVideos : []),
      ].filter((v) => !v.youtube_video_id); // Skip already uploaded

      for (const video of allVideos) {
        // Skip if already processed in this session
        if (processedVideosRef.current.has(video.id)) continue;

        try {
          processedVideosRef.current.add(video.id);

          // Auto-process pending_review videos: sanitize + rewrite + upload
          if (video.status === "pending_review") {
            // Step 1: Sanitize metadata with defaults
            let sanitizedData;
            try {
              sanitizedData = await sanitizeMetadata({
                title: video.title,
                description: video.description,
                tags: video.tags || [],
                extra_tags:
                  settings.defaultExtraTags
                    ?.split(",")
                    .map((t) => t.trim())
                    .filter(Boolean) || [],
                extra_description: settings.defaultExtraDescription || "",
              });
            } catch (err) {
              console.error(`Sanitize failed for ${video.id}:`, err);
              // Fallback: manual append
              sanitizedData = {
                title: video.title,
                description:
                  (video.description || "") +
                  (settings.defaultExtraDescription
                    ? "\n\n" + settings.defaultExtraDescription
                    : ""),
                tags: [
                  ...(video.tags || []),
                  ...(settings.defaultExtraTags
                    ?.split(",")
                    .map((t) => t.trim())
                    .filter(Boolean) || []),
                ],
              };
            }

            // Step 2: Attempt Gemini AI rewrite
            let finalData = sanitizedData;
            try {
              const rewriteResult = await rewriteMetadata({
                title: sanitizedData.title,
                description: sanitizedData.description,
                tags: sanitizedData.tags,
              });
              finalData = rewriteResult;
              // Log success but don't show toast yet (will show after upload)
            } catch (err) {
              console.error(`Gemini rewrite failed for ${video.id}:`, err);
              // Use sanitized version, Gemini will be skipped gracefully
            }

            // Step 3: Update video with processed metadata
            try {
              await updateVideo(video.id, finalData);
            } catch (err) {
              console.error(`Update metadata failed for ${video.id}:`, err);
              // Continue anyway, metadata update failed but we can still try upload
            }
          }

          // Step 4: Trigger upload (both pending_review and ready_to_upload)
          await triggerUpload(video.id, settings.videoPrivacy);
          toast.success(`Auto-uploaded: ${video.title || video.id}`);
        } catch (err) {
          // Remove from processed set to allow retry on next cycle
          processedVideosRef.current.delete(video.id);
          // Ignore 409 (already uploading) and similar idempotency errors
          if (
            !err.message?.includes("409") &&
            !err.message?.includes("already")
          ) {
            console.error(`Auto-upload failed for ${video.id}:`, err.message);
          }
        }
      }
    } catch {
      // Silently ignore network errors during polling
    }
  };

  useEffect(() => {
    const startInterval = () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
      // 5 minutes default polling (user can adjust in settings, min 1 minute)
      const settings = getSettings();
      const intervalMs = Math.max(
        60000,
        (settings.pollIntervalSeconds || 300) * 1000,
      );
      intervalRef.current = setInterval(run, intervalMs);
      run(); // Run immediately on start
    };

    const onSettingsUpdate = () => {
      startInterval(); // Restart with new interval if settings change
    };

    window.addEventListener(SETTINGS_UPDATED_EVENT, onSettingsUpdate);
    startInterval();

    return () => {
      window.removeEventListener(SETTINGS_UPDATED_EVENT, onSettingsUpdate);
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, []);
}
