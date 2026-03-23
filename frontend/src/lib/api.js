import axios from "axios";
import { supabase } from "./supabase";

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
});

// Inject Supabase auth token on every request
apiClient.interceptors.request.use(async (config) => {
  const { data } = await supabase.auth.getSession();
  const token = data?.session?.access_token;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Normalize error responses
apiClient.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      return Promise.reject(new Error("Unauthorized: please log in again"));
    }

    const message =
      err.response?.data?.detail ||
      err.response?.data?.message ||
      err.message ||
      "An unknown error occurred";
    return Promise.reject(
      new Error(
        typeof message === "string" ? message : JSON.stringify(message),
      ),
    );
  },
);

// ---- Videos ----
export const fetchVideo = (id) =>
  apiClient.get(`/api/videos/${id}`).then((r) => r.data);

export const fetchVideos = (status, loadAll = false) => {
  const params = {};
  if (status) {
    params.status = status;
  }
  if (loadAll) {
    params.load_all = true;
  }
  return apiClient.get("/api/videos/", { params }).then((r) => {
    if (Array.isArray(r.data)) {
      return r.data;
    }
    if (Array.isArray(r.data?.data)) {
      return r.data.data;
    }
    return [];
  });
};

export const createVideo = (payload) =>
  apiClient.post("/api/videos/", payload).then((r) => r.data);

export const updateVideo = (id, payload) =>
  apiClient.patch(`/api/videos/${id}`, payload).then((r) => r.data);

export const deleteVideo = (id) =>
  apiClient.delete(`/api/videos/${id}`).then((r) => r.data);

// ---- Upload ----
export const triggerUpload = (id, privacy = "private") =>
  apiClient
    .post(`/api/upload/${id}`, null, { params: { privacy } })
    .then((r) => r.data);

export const cancelUpload = (id) =>
  apiClient.post(`/api/upload/${id}/cancel`).then((r) => r.data);

export const retryUpload = (id) =>
  apiClient.post(`/api/upload/${id}/retry`).then((r) => r.data);

// ---- Metadata ----
export const sanitizeMetadata = (payload) =>
  apiClient.post("/api/metadata/sanitize", payload).then((r) => r.data);

export const rewriteMetadata = (payload) =>
  apiClient.post("/api/metadata/rewrite", payload).then((r) => r.data);

export default apiClient;
