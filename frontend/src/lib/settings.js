const SETTINGS_KEY = "yt_automation_settings";
export const SETTINGS_UPDATED_EVENT = "yt_automation_settings_updated";

const defaults = {
  autoUploadEnabled: false,
  defaultExtraDescription: "",
  defaultExtraTags: "",
  pollIntervalSeconds: 300, // 5 minutes default
  videoPrivacy: "private", // 'private', 'unlisted', 'public'
};

export function getSettings() {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY);
    return raw ? { ...defaults, ...JSON.parse(raw) } : { ...defaults };
  } catch {
    return { ...defaults };
  }
}

export function saveSettings(settings) {
  localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(SETTINGS_UPDATED_EVENT));
  }
}
