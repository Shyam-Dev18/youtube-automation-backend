import { useState, useEffect, useCallback } from "react";
import { fetchVideos } from "../lib/api";

export function useVideos(status, loadAll = false, page = 1, perPage = 25) {
  const [videos, setVideos] = useState([]);
  const [meta, setMeta] = useState({ limit: perPage, offset: 0, count: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(
    async (onDemandLoadAll = false) => {
      setLoading(true);
      setError(null);
      try {
        const shouldLoadAll = onDemandLoadAll || loadAll;
        const offset = Math.max(0, (page - 1) * perPage);
        const result = await fetchVideos({
          status: status === "all" ? null : status,
          loadAll: shouldLoadAll,
          limit: perPage,
          offset,
        });
        setVideos(result.items || []);
        setMeta(result.meta || { limit: perPage, offset, count: 0 });
      } catch (err) {
        setError(err.message);
        setVideos([]);
        setMeta({ limit: perPage, offset: 0, count: 0 });
      } finally {
        setLoading(false);
      }
    },
    [status, loadAll, page, perPage],
  );

  useEffect(() => {
    load();
  }, [load]);

  return {
    videos,
    meta,
    loading,
    error,
    reload: load,
    loadAll: () => load(true),
  };
}
