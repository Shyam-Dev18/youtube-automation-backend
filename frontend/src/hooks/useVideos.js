import { useState, useEffect, useCallback } from "react";
import { fetchVideos } from "../lib/api";

export function useVideos(status, loadAll = false) {
  const [videos, setVideos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(
    async (onDemandLoadAll = false) => {
      setLoading(true);
      setError(null);
      try {
        const shouldLoadAll = onDemandLoadAll || loadAll;
        const data = await fetchVideos(
          status === "all" ? null : status,
          shouldLoadAll,
        );
        if (Array.isArray(data)) {
          setVideos(data);
        } else {
          setVideos([]);
          setError("Invalid video list response from server");
        }
      } catch (err) {
        setError(err.message);
        setVideos([]);
      } finally {
        setLoading(false);
      }
    },
    [status, loadAll],
  );

  useEffect(() => {
    load();
  }, [load]);

  return { videos, loading, error, reload: load, loadAll: () => load(true) };
}
