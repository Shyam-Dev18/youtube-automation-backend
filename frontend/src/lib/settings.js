const STORAGE_KEY = "yt_automation_settings";
export const SETTINGS_UPDATED_EVENT = "yt-automation-settings-updated";

const DEFAULT_SETTINGS = {
  autoUploadEnabled: false,
  pollIntervalSeconds: 300,
  videoPrivacy: "private",
  defaultExtraTags: "",
  defaultExtraDescription: "",
  rateLimitUploadPerMinute: 30,
  rateLimitMetadataPerMinute: 20,
  rateLimitGeneralPerMinute: 120,
};

function normalizeSettings(raw) {
  const merged = { ...DEFAULT_SETTINGS, ...(raw || {}) };
  const interval = Number(merged.pollIntervalSeconds);
  merged.pollIntervalSeconds = Number.isFinite(interval)
    ? Math.min(3600, Math.max(60, Math.floor(interval)))
    : DEFAULT_SETTINGS.pollIntervalSeconds;

  if (!["private", "unlisted", "public"].includes(merged.videoPrivacy)) {
    merged.videoPrivacy = DEFAULT_SETTINGS.videoPrivacy;
  }

  merged.autoUploadEnabled = Boolean(merged.autoUploadEnabled);
  merged.defaultExtraTags = String(merged.defaultExtraTags || "");
  merged.defaultExtraDescription = String(merged.defaultExtraDescription || "");
  merged.rateLimitUploadPerMinute = Math.min(
    2000,
    Math.max(1, Number(merged.rateLimitUploadPerMinute) || 30),
  );
  merged.rateLimitMetadataPerMinute = Math.min(
    2000,
    Math.max(1, Number(merged.rateLimitMetadataPerMinute) || 20),
  );
  merged.rateLimitGeneralPerMinute = Math.min(
    2000,
    Math.max(1, Number(merged.rateLimitGeneralPerMinute) || 120),
  );

  return merged;
}

export function fromBackendSettings(payload = {}) {
  return normalizeSettings({
    autoUploadEnabled: payload.auto_upload_enabled,
    pollIntervalSeconds: payload.auto_upload_interval_seconds,
    videoPrivacy: payload.video_privacy,
    defaultExtraTags: payload.default_extra_tags,
    defaultExtraDescription: payload.default_extra_description,
    rateLimitUploadPerMinute: payload.rate_limit_upload_per_minute,
    rateLimitMetadataPerMinute: payload.rate_limit_metadata_per_minute,
    rateLimitGeneralPerMinute: payload.rate_limit_general_per_minute,
  });
}

export function toBackendSettings(payload = {}) {
  const normalized = normalizeSettings(payload);
  return {
    auto_upload_enabled: normalized.autoUploadEnabled,
    auto_upload_interval_seconds: normalized.pollIntervalSeconds,
    video_privacy: normalized.videoPrivacy,
    default_extra_tags: normalized.defaultExtraTags,
    default_extra_description: normalized.defaultExtraDescription,
    rate_limit_upload_per_minute: normalized.rateLimitUploadPerMinute,
    rate_limit_metadata_per_minute: normalized.rateLimitMetadataPerMinute,
    rate_limit_general_per_minute: normalized.rateLimitGeneralPerMinute,
  };
}

export function getSettings() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return { ...DEFAULT_SETTINGS };
    return normalizeSettings(JSON.parse(raw));
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

export function saveSettings(next) {
  const normalized = normalizeSettings(next);
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(normalized));
  window.dispatchEvent(
    new CustomEvent(SETTINGS_UPDATED_EVENT, { detail: normalized }),
  );
  return normalized;
}

export function getDefaultSettings() {
  return { ...DEFAULT_SETTINGS };
}
