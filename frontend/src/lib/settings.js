const STORAGE_KEY = "yt_automation_settings";
export const SETTINGS_UPDATED_EVENT = "yt-automation-settings-updated";

const DEFAULT_SETTINGS = {
  autoUploadEnabled: false,
  pollIntervalSeconds: 300,
  videoPrivacy: "private",
  defaultExtraTags: "",
  defaultExtraDescription: "",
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

  return merged;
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
