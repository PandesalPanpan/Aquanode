// Calibration: correction values the ESP32 measures itself (probe in a known sample) and keeps in flash.
// The Dashboard starts a measurement with a Command and shows what the device reports in status.cal;
// it never writes the numbers. The rules below mirror firmware/include/ph_fit.h and config.h.

export const CAL_COMMANDS = ['cal_turbidity', 'cal_ph', 'cal_reset_turbidity', 'cal_reset_ph'];
// A calibration measured late is wrong (the probe may be back in the tank), so these expire after 25 s,
// not 5 min like feed/pump. The Dashboard waits 30 s, so once it says "didn't answer" it can no longer run.
export const CAL_MAX_AGE_MS = 25_000;
export const COMMAND_WAIT_MS = 30_000;

// pH buffer packets sold for pH meters. 6.86 / 4.01 / 9.18 are the usual powder packets; some sets say 7.00 / 4.00 / 10.01.
export const PH_BUFFERS = [4.01, 6.86, 7.0, 9.18];
export const PH_BUFFER = { min: 1, max: 13 };
export const DEFAULT_PH = { slope: -5.7, offset: 21.34 };
const SAME_BUFFER = 1.0;
const SLOPE = { min: 2, max: 15 };
const MIN_DELTA_V = 0.05;

export const validBuffer = (b) => typeof b === 'number' && Number.isFinite(b) && b >= PH_BUFFER.min && b <= PH_BUFFER.max;

// Which saved point a new buffer replaces: one within 1 pH of it, else the empty slot, else the older point.
export function phSlotFor(points, buffer) {
  const same = points.findIndex((p) => Math.abs(p.buffer - buffer) < SAME_BUFFER);
  if (same >= 0) return same;
  if (points.length < 2) return points.length;
  return points[0].ts <= points[1].ts ? 0 : 1;
}

// One point: default slope, line moved through it. Two: the line through both.
// Returns { slope, offset } or { error } with the same wording as the firmware.
export function phFit(points) {
  if (!points.length) return { error: 'no buffer measured' };
  if (points.length === 1) {
    const slope = DEFAULT_PH.slope;
    return { slope, offset: points[0].buffer - slope * points[0].v };
  }
  const [a, b] = points;
  const dv = a.v - b.v;
  if (Math.abs(dv) < MIN_DELTA_V) return { error: 'the probe gave the same voltage in both buffers: check that it is plugged in and was moved to the other buffer' };
  const slope = (a.buffer - b.buffer) / dv;
  if (slope > 0) return { error: 'higher pH gave a higher voltage, the opposite of this probe: check that the buffer values match the cups' };
  if (-slope < SLOPE.min || -slope > SLOPE.max) return { error: 'the two readings are too far from a normal pH probe: rinse the probe, wait for a steady voltage, and measure both buffers again' };
  return { slope, offset: a.buffer - slope * a.v };
}

// Adds a measured buffer to a pH calibration ({ slope, offset, ts, points }). Returns the new one, or { error }.
export function addPhPoint(cal, buffer, v, ts = Date.now()) {
  if (!validBuffer(buffer)) return { error: 'choose the pH printed on the buffer packet (1 to 13)' };
  const points = [...(cal?.points ?? [])];
  points[phSlotFor(points, buffer)] = { buffer, v, ts };
  const fit = phFit(points);
  return fit.error ? fit : { ...fit, ts, points };
}

// How sure we are of each sensor, for the Dashboard. ts missing = never calibrated (factory guess).
export function calSummary(cal) {
  const turbidity = cal?.turbidity ?? {};
  const ph = cal?.ph ?? {};
  const points = Array.isArray(ph.points) ? [...ph.points].sort((a, b) => b.buffer - a.buffer) : [];
  return {
    turbidity: { done: !!turbidity.ts, ts: turbidity.ts ?? null, clearV: turbidity.clearV ?? null, offsetV: turbidity.offsetV ?? 0 },
    ph: { done: !!ph.ts, ts: ph.ts ?? null, points, slope: ph.slope ?? DEFAULT_PH.slope, offset: ph.offset ?? DEFAULT_PH.offset },
  };
}
