const SETTINGS_KEY = 'yt_automation_settings'

const defaults = {
  autoUploadEnabled: false,
  defaultExtraDescription: '',
  defaultExtraTags: '',
  pollIntervalSeconds: 10,
}

export function getSettings() {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY)
    return raw ? { ...defaults, ...JSON.parse(raw) } : { ...defaults }
  } catch {
    return { ...defaults }
  }
}

export function saveSettings(settings) {
  localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings))
}
