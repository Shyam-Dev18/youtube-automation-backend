import { useCallback, useEffect, useRef } from "react";
import toast from "react-hot-toast";
import {
  fetchAppSettings,
  fetchVideos,
  updateVideo,
  triggerUpload,
  sanitizeMetadata,
  rewriteMetadata,
} from "../lib/api";
import {
  fromBackendSettings,
  getSettings,
  SETTINGS_UPDATED_EVENT,
} from "../lib/settings";

const RUN_COOLDOWN_MS = 3000;
const VIDEO_RETRY_COOLDOWN_MS = 60000;
const SETTINGS_SYNC_MS = 60000;

export function useAutoUpload() {
  const intervalRef = useRef(null);
  const attemptedVideosRef = useRef(new Map());
  const runningRef = useRef(false);
  const lastRunRef = useRef(0);
  const settingsRef = useRef(getSettings());
  const lastSettingsSyncRef = useRef(0);

  const canAttemptVideo = (videoId) => {
    const lastAttemptAt = attemptedVideosRef.current.get(videoId) || 0;
    return Date.now() - lastAttemptAt >= VIDEO_RETRY_COOLDOWN_MS;
  };

  const markVideoAttempt = (videoId) => {
    attemptedVideosRef.current.set(videoId, Date.now());
  };

  const loadEffectiveSettings = async () => {
    settingsRef.current = getSettings();
    const now = Date.now();
    if (now - lastSettingsSyncRef.current < SETTINGS_SYNC_MS) {
      return settingsRef.current;
    }

    try {
      const remote = await fetchAppSettings();
      const normalized = fromBackendSettings(remote);
      settingsRef.current = normalized;
      lastSettingsSyncRef.current = now;
      return normalized;
    } catch {
      return settingsRef.current;
    }
  };

  const run = useCallback(async () => {
    if (runningRef.current) return;
    if (Date.now() - lastRunRef.current < RUN_COOLDOWN_MS) return;

    runningRef.current = true;
    lastRunRef.current = Date.now();

    const settings = await loadEffectiveSettings();
    if (!settings.autoUploadEnabled) {
      runningRef.current = false;
      return;
    }

    try {
      // Fetch active queue once, then filter statuses in memory.
      const queueResp = await fetchVideos({
        loadAll: false,
        limit: 100,
        offset: 0,
      });

      const queueVideos = Array.isArray(queueResp.items) ? queueResp.items : [];

      const allVideos = [...queueVideos].filter(
        (v) =>
          !v.youtube_video_id &&
          (v.status === "pending_review" || v.status === "ready_to_upload"),
      );

      const currentIds = new Set(allVideos.map((v) => v.id));
      for (const trackedId of attemptedVideosRef.current.keys()) {
        if (!currentIds.has(trackedId)) {
          attemptedVideosRef.current.delete(trackedId);
        }
      }

      for (const video of allVideos) {
        // Retry videos with a cooldown instead of permanently skipping them.
        if (!canAttemptVideo(video.id)) continue;

        try {
          markVideoAttempt(video.id);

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
          // Allow immediate retry on next cycle for errors.
          attemptedVideosRef.current.delete(video.id);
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
    } finally {
      runningRef.current = false;
    }
  }, []);

  useEffect(() => {
    const startInterval = () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
      // 5 minutes default polling (user can adjust in settings, min 1 minute)
      settingsRef.current = getSettings();
      const settings = settingsRef.current;
      const intervalMs = Math.max(
        60000,
        (settings.pollIntervalSeconds || 300) * 1000,
      );
      intervalRef.current = setInterval(run, intervalMs);
      run(); // Run immediately on start
    };

    const onSettingsUpdate = () => {
      settingsRef.current = getSettings();
      lastSettingsSyncRef.current = 0;
      startInterval(); // Restart with new interval if settings change
    };

    window.addEventListener(SETTINGS_UPDATED_EVENT, onSettingsUpdate);
    startInterval();

    return () => {
      window.removeEventListener(SETTINGS_UPDATED_EVENT, onSettingsUpdate);
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [run]);
}
