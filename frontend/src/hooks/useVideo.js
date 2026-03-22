import { useState, useEffect, useCallback } from "react";
import {
  fetchVideos,
  updateVideo as apiUpdateVideo,
  triggerUpload as apiTriggerUpload,
  sanitizeMetadata as apiSanitizeMetadata,
  cancelUpload as apiCancelUpload,
} from "../lib/api";

export function useVideo(videoId) {
  const [video, setVideo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [sanitizing, setSanitizing] = useState(false);
  const [error, setError] = useState(null);

  const load = useCallback(
    async (options = {}) => {
      const { silent = false } = options;
      if (!videoId) return;
      if (!silent) {
        setLoading(true);
      }
      setError(null);
      try {
        const data = await fetchVideos(null);
        if (!Array.isArray(data)) {
          setError("Invalid video list response from server");
          return;
        }
        const found = data.find((v) => v.id === videoId);
        if (found) {
          setVideo(found);
          return;
        }
        setError("Video not found");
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
      const updated = await apiUpdateVideo(videoId, updates);
      setVideo((prev) => ({ ...prev, ...updated }));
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
      const result = await apiTriggerUpload(videoId);
      // Optimistic update
      setVideo((prev) => ({ ...prev, status: "uploading" }));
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

  const sanitize = async (extraTags, extraDescription) => {
    if (!video) return;
    setSanitizing(true);
    setError(null);
    try {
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
      setVideo((prev) => ({ ...prev, ...updated }));
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setSanitizing(false);
    }
  };

  return {
    video,
    loading,
    saving,
    uploading,
    sanitizing,
    error,
    reload: load,
    saveVideo,
    triggerUpload,
    cancelUpload,
    sanitize,
  };
}
