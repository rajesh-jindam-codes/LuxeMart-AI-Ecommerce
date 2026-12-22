const PREFIX = 'luxemart_cache_v1:'

export function readCache(key) {
  try {
    const raw = localStorage.getItem(PREFIX + key)
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (!parsed || !Array.isArray(parsed.data)) return null
    return parsed.data
  } catch {
    return null
  }
}

export function writeCache(key, data) {
  try {
    if (!Array.isArray(data)) return
    localStorage.setItem(PREFIX + key, JSON.stringify({ data, ts: Date.now() }))
  } catch {
    // Ignore storage quota or private-mode errors
  }
}
