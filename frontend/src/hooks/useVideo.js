import { useState, useEffect, useCallback } from "react";
import {
  fetchVideo,
  updateVideo as apiUpdateVideo,
  deleteVideo as apiDeleteVideo,
  triggerUpload as apiTriggerUpload,
  sanitizeMetadata as apiSanitizeMetadata,
  rewriteMetadata as apiRewriteMetadata,
  cancelUpload as apiCancelUpload,
  retryUpload as apiRetryUpload,
} from "../lib/api";
import { getSettings } from "../lib/settings";

const ACTION_COOLDOWN_MS = 1200;

export function useVideo(videoId) {
  const [video, setVideo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [sanitizing, setSanitizing] = useState(false);
  const [rewriting, setRewriting] = useState(false);
  const [error, setError] = useState(null);
  const [lastActionAt, setLastActionAt] = useState(0);

  const ensureCooldown = () => {
    const now = Date.now();
    if (now - lastActionAt < ACTION_COOLDOWN_MS) {
      throw new Error("Please wait a moment before trying again");
    }
    setLastActionAt(now);
  };

  const load = useCallback(
    async (options = {}) => {
      const { silent = false } = options;
      if (!videoId) return;
      if (!silent) {
        setLoading(true);
      }
      setError(null);
      try {
        const data = await fetchVideo(videoId);
        setVideo(data);
      } catch (err) {
        setError(err.message);
      } finally {
        if (!silent) {
          setLoading(false);
        }
      }
    },
    [videoId],
  );

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!video || video.status !== "uploading") return;

    const interval = setInterval(() => {
      load({ silent: true });
    }, 5000);

    return () => clearInterval(interval);
  }, [video, load]);

  const saveVideo = async (updates) => {
    setSaving(true);
    setError(null);
    try {
      ensureCooldown();
      const updated = await apiUpdateVideo(videoId, updates);
      setVideo((prev) => ({ ...(prev || {}), ...(updated || {}) }));
      return updated;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setSaving(false);
    }
  };

  const triggerUpload = async () => {
    setUploading(true);
    setError(null);
    try {
      ensureCooldown();
      const settings = getSettings();
      const result = await apiTriggerUpload(videoId, settings.videoPrivacy);
      const status = result.data?.status || "uploading";
      setVideo((prev) => ({ ...(prev || {}), status }));
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setUploading(false);
    }
  };

  const cancelUpload = async () => {
    setUploading(true);
    setError(null);
    try {
      ensureCooldown();
      const result = await apiCancelUpload(videoId);
      await load({ silent: true });
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setUploading(false);
    }
  };

  const retryUpload = async () => {
    setUploading(true);
    setError(null);
    try {
      ensureCooldown();
      const result = await apiRetryUpload(videoId);
      // Reload to get updated status
      await load({ silent: true });
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setUploading(false);
    }
  };

  const sanitize = async (extraTags, extraDescription) => {
    if (!video) return;
    setSanitizing(true);
    setError(null);
    try {
      ensureCooldown();
      const result = await apiSanitizeMetadata({
        title: video.title || "",
        description: video.description || "",
        tags: video.tags || [],
        extra_tags: extraTags
          ? extraTags
              .split(",")
              .map((t) => t.trim())
              .filter(Boolean)
          : [],
        extra_description: extraDescription || "",
      });
      // Auto-save sanitized metadata
      const updated = await apiUpdateVideo(videoId, {
        title: result.title,
        description: result.description,
        tags: result.tags,
      });
      setVideo((prev) => ({ ...(prev || {}), ...(updated || {}) }));
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setSanitizing(false);
    }
  };

  const rewriteWithAI = async () => {
    if (!video) return;
    setRewriting(true);
    setError(null);
    try {
      ensureCooldown();
      const result = await apiRewriteMetadata({
        title: video.title || "",
        description: video.description || "",
        tags: video.tags || [],
      });

      const updated = await apiUpdateVideo(videoId, {
        title: result.title,
        description: result.description,
        tags: result.tags,
      });

      setVideo((prev) => ({ ...(prev || {}), ...(updated || {}) }));
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setRewriting(false);
    }
  };

  const deleteVideo = async () => {
    setSaving(true);
    setError(null);
    try {
      await apiDeleteVideo(videoId);
      return true;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setSaving(false);
    }
  };

  return {
    video,
    loading,
    saving,
    uploading,
    sanitizing,
    rewriting,
    error,
    reload: load,
    saveVideo,
    triggerUpload,
    cancelUpload,
    retryUpload,
    sanitize,
    rewriteWithAI,
    deleteVideo,
  };
}
