import axios from "axios";
import { supabase } from "./supabase";

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const STATIC_API_KEY = import.meta.env.VITE_BACKEND_API_KEY || "";

class ApiError extends Error {
  constructor(message, options = {}) {
    super(message);
    this.name = "ApiError";
    this.code = options.code;
    this.status = options.status;
    this.requestId = options.requestId;
    this.retryAfter = options.retryAfter;
  }
}

const getRuntimeApiKey = () => {
  try {
    return window.localStorage.getItem("yt_backend_api_key") || "";
  } catch {
    return "";
  }
};

const resolveApiKey = () => (STATIC_API_KEY || getRuntimeApiKey()).trim();

const unwrapEnvelope = (payload) => {
  if (payload && typeof payload === "object" && "success" in payload) {
    if (payload.success === true) {
      return {
        data: payload.data,
        meta: payload.meta || {},
        message: payload.message || "OK",
      };
    }

    const err = payload.error || {};
    throw new ApiError(err.message || "Request failed", {
      code: err.code,
      requestId: err.request_id,
    });
  }

  return { data: payload, meta: {}, message: "OK" };
};

const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
});

apiClient.interceptors.request.use(async (config) => {
  config.headers = config.headers || {};

  const apiKey = resolveApiKey();
  if (apiKey) {
    config.headers["X-API-Key"] = apiKey;
  }

  const { data } = await supabase.auth.getSession();
  const token = data?.session?.access_token;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (res) => res,
  (err) => {
    const status = err.response?.status;
    const retryAfterHeader = err.response?.headers?.["retry-after"];
    const retryAfter = retryAfterHeader ? Number(retryAfterHeader) : null;

    try {
      const payload = err.response?.data;
      if (payload?.error) {
        const normalized = new ApiError(
          payload.error.message || "Request failed",
          {
            code: payload.error.code,
            status,
            requestId: payload.error.request_id,
            retryAfter,
          },
        );
        return Promise.reject(normalized);
      }
    } catch {
      // fall through to generic handling
    }

    if (status === 401) {
      return Promise.reject(
        new ApiError("Unauthorized: please log in again", {
          code: "auth_required",
          status,
          retryAfter,
        }),
      );
    }

    const fallbackMessage =
      err.response?.data?.detail ||
      err.response?.data?.message ||
      err.message ||
      "An unknown error occurred";

    return Promise.reject(
      new ApiError(
        typeof fallbackMessage === "string"
          ? fallbackMessage
          : JSON.stringify(fallbackMessage),
        {
          code: "request_failed",
          status,
          retryAfter,
        },
      ),
    );
  },
);

export const fetchVideo = (id) =>
  apiClient.get(`/api/videos/${id}`).then((r) => unwrapEnvelope(r.data).data);

export const fetchVideos = ({
  status,
  loadAll = false,
  limit = 50,
  offset = 0,
} = {}) => {
  const params = {};
  if (status) params.status = status;
  if (loadAll) params.load_all = true;
  params.limit = limit;
  params.offset = offset;

  return apiClient.get("/api/videos/", { params }).then((r) => {
    const { data, meta } = unwrapEnvelope(r.data);
    return {
      items: Array.isArray(data) ? data : [],
      meta,
    };
  });
};

export const createVideo = (payload) =>
  apiClient
    .post("/api/videos/", payload)
    .then((r) => unwrapEnvelope(r.data).data);

export const updateVideo = (id, payload) =>
  apiClient
    .patch(`/api/videos/${id}`, payload)
    .then((r) => unwrapEnvelope(r.data).data);

export const deleteVideo = (id) =>
  apiClient
    .delete(`/api/videos/${id}`)
    .then((r) => unwrapEnvelope(r.data).data);

export const triggerUpload = (id, privacy = "private") =>
  apiClient
    .post(`/api/upload/${id}`, null, { params: { privacy } })
    .then((r) => unwrapEnvelope(r.data));

export const cancelUpload = (id) =>
  apiClient
    .post(`/api/upload/${id}/cancel`)
    .then((r) => unwrapEnvelope(r.data));

export const retryUpload = (id) =>
  apiClient.post(`/api/upload/${id}/retry`).then((r) => unwrapEnvelope(r.data));

export const sanitizeMetadata = (payload) =>
  apiClient
    .post("/api/metadata/sanitize", payload)
    .then((r) => unwrapEnvelope(r.data).data);

export const rewriteMetadata = (payload) =>
  apiClient
    .post("/api/metadata/rewrite", payload)
    .then((r) => unwrapEnvelope(r.data).data);

export const fetchAppSettings = () =>
  apiClient.get("/api/settings/").then((r) => unwrapEnvelope(r.data).data);

export const updateAppSettings = (payload) =>
  apiClient
    .put("/api/settings/", payload)
    .then((r) => unwrapEnvelope(r.data).data);

export default apiClient;
