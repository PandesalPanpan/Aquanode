// Shared defaults + device id. Mirrors docs/PLAN.md "Data model". Timestamps (ts) are epoch milliseconds.
export const DEVICE_ID = 'bench-01';

export const DEFAULT_SETTINGS = {
  readingIntervalSec: 10,
  pump: { enabled: true, onMin: 15, offMin: 45 },
  // spinSec: how long the feeder screw turns for a small / medium / large portion. stopUs: the servo's "stop" pulse.
  feed: { enabled: true, times: ['08:00', '18:00'], portion: 2, skipIfTurbid: true, spinSec: [3, 3, 3], stopUs: 1500 },
  safe: {
    ph: { min: 6.8, max: 7.6 },
    tempC: { min: 22, max: 28 },
    turbidityNTU: { max: 50 },
  },
};

// How often the device takes a Reading. The firmware applies the same limits (settings_store.cpp).
export const READING_INTERVAL = { min: 2, max: 3600, fallback: 10 };

// Whole seconds within READING_INTERVAL; anything unusable (blank, text, NaN) falls back to 10.
export function cleanIntervalSec(value) {
  const n = Math.round(Number(value));
  if (value == null || value === '' || !Number.isFinite(n)) return READING_INTERVAL.fallback;
  return Math.min(READING_INTERVAL.max, Math.max(READING_INTERVAL.min, n));
}

// Feeder tuning limits. The firmware applies the same ones (SPIN_MS_* and STOP_US_* in config.h).
export const SPIN_SEC = { min: 0.3, max: 20, fallback: 3 };
export const STOP_US = { min: 1400, max: 1600, fallback: 1500 };

const clampOr = (value, { min, max, fallback }, digits) => {
  const n = Number(value);
  if (value == null || value === '' || !Number.isFinite(n)) return fallback;
  const f = 10 ** digits;
  return Math.min(max, Math.max(min, Math.round(n * f) / f));
};
// Seconds per portion, to 0.1 s; three values (small, medium, large).
export function cleanSpinSec(list) {
  const arr = Array.isArray(list) ? list : [];
  return [0, 1, 2].map((i) => clampOr(arr[i], SPIN_SEC, 1));
}
export const cleanStopUs = (value) => clampOr(value, STOP_US, 0);

export const METRICS = [
  { key: 'ph', label: 'pH', unit: '', digits: 2 },
  { key: 'tempC', label: 'Temperature', unit: '°C', digits: 1 },
  { key: 'turbidityNTU', label: 'Turbidity', unit: 'NTU', digits: 0 },
];

// Deep-merge stored settings over defaults, so a partial or old settings object never breaks the UI or device.
export function mergeSettings(stored, defaults = DEFAULT_SETTINGS) {
  if (stored == null || typeof stored !== 'object' || Array.isArray(stored)) return stored ?? defaults;
  const out = Array.isArray(defaults) ? [...defaults] : { ...defaults };
  for (const [k, v] of Object.entries(stored)) {
    const d = defaults?.[k];
    out[k] = d && typeof d === 'object' && !Array.isArray(d) && v && typeof v === 'object' && !Array.isArray(v) ? mergeSettings(v, d) : v;
  }
  return out;
}

// Returns null if in range, else 'low' | 'high'.
export function outOfRange(metric, value, safe) {
  const r = safe?.[metric];
  if (!r || value == null) return null;
  if (r.min != null && value < r.min) return 'low';
  if (r.max != null && value > r.max) return 'high';
  return null;
}
