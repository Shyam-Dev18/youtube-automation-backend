import { useEffect, useRef } from "react";
import toast from "react-hot-toast";
import { fetchVideos, triggerUpload } from "../lib/api";
import { getSettings, SETTINGS_UPDATED_EVENT } from "../lib/settings";

export function useAutoUpload() {
  const intervalRef = useRef(null);

  useEffect(() => {
    const run = async () => {
      const settings = getSettings();
      if (!settings.autoUploadEnabled) return;

      try {
        const readyVideos = await fetchVideos("ready_to_upload");
        if (!Array.isArray(readyVideos)) return;
        for (const video of readyVideos) {
          // Guard: only trigger if status is exactly ready_to_upload and no youtube_video_id
          if (video.status === "ready_to_upload" && !video.youtube_video_id) {
            try {
              await triggerUpload(video.id);
              toast.success(`Auto-upload started: ${video.title || video.id}`);
            } catch (err) {
              // 409 = already uploading, not an error
              if (
                !err.message?.includes("409") &&
                !err.message?.includes("already")
              ) {
                toast.error(
                  `Auto-upload failed for ${video.id}: ${err.message}`,
                );
              }
            }
          }
        }
      } catch {
        // Silently ignore network errors in auto-upload polling
      }
    };

    const startInterval = () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
      const settings = getSettings();
      const intervalMs = Math.max(5, settings.pollIntervalSeconds || 10) * 1000;
      intervalRef.current = setInterval(run, intervalMs);
      run();
    };

    const onSettingsUpdate = () => {
      startInterval();
    };

    window.addEventListener(SETTINGS_UPDATED_EVENT, onSettingsUpdate);
    startInterval();

    return () => {
      window.removeEventListener(SETTINGS_UPDATED_EVENT, onSettingsUpdate);
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, []);
}
