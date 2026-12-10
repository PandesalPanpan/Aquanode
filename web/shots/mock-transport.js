// Stand-in for src/data/transport.js, used only by shots/vite.config.js to take report screenshots.
// Same exports, no Firebase. ?scene= picks the state:
//   login | good (default) | pump | feed | skip | alert | offline
// Commands work (feed, pump, calibration, save settings), so the page can still be clicked through.
import { DEFAULT_SETTINGS } from '../src/data/defaults.js';

const scene = new URLSearchParams(location.search).get('scene') || 'good';
const now = Date.now();
const MIN = 60_000, HOUR = 60 * MIN, DAY = 24 * HOUR;

// Repeatable noise, so every run draws the same chart.
let seed = 7;
const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };

// ---------- the tank in each scene ----------
const latestFor = {
  good: { ph: 7.18, tempC: 25.4, turbidityNTU: 9 },
  pump: { ph: 7.21, tempC: 25.3, turbidityNTU: 11 },
  feed: { ph: 7.16, tempC: 25.5, turbidityNTU: 10 },
  skip: { ph: 7.12, tempC: 25.6, turbidityNTU: 74 },
  alert: { ph: 6.42, tempC: 29.6, turbidityNTU: 18 },
  offline: { ph: 7.2, tempC: 25.1, turbidityNTU: 12 },
};
const L = latestFor[scene] ?? latestFor.good;
const lastSeen = scene === 'offline' ? now - 42 * MIN : now - 4000;

// 240 readings, 10 s apart (40 min), drifting toward the scene's current values.
const readings = Array.from({ length: 240 }, (_, i) => {
  const k = i / 239;                                  // 0 = oldest, 1 = now
  const wave = Math.sin(i / 18);
  return {
    id: `r${i}`,
    ts: lastSeen - (239 - i) * 10_000,
    ph: +(7.24 + (L.ph - 7.24) * k * k + wave * 0.03 + (rnd() - 0.5) * 0.02).toFixed(2),
    tempC: +(25.2 + (L.tempC - 25.2) * k * k + wave * 0.15 + (rnd() - 0.5) * 0.1).toFixed(2),
    turbidityNTU: Math.max(0, Math.round(8 + (L.turbidityNTU - 8) * k * k * k + (rnd() - 0.5) * 3)),
    phV: +(2.47 + (rnd() - 0.5) * 0.004).toFixed(3),
    turbidityV: +(3.38 - L.turbidityNTU * 0.0011).toFixed(3),
  };
});
readings[239] = { ...readings[239], ...L };
const latest = { ...readings[239] };

const cal = {
  turbidity: { ts: now - 2 * DAY - 3 * HOUR, clearV: 3.412, offsetV: 0.028 },
  ph: {
    ts: now - 2 * DAY - 2 * HOUR, slope: -5.62, offset: 21.07,
    points: [
      { buffer: 6.86, v: 2.528, ts: now - 2 * DAY - 2.2 * HOUR },
      { buffer: 4.01, v: 3.035, ts: now - 2 * DAY - 2 * HOUR },
    ],
  },
};

const status = {
  online: scene !== 'offline',
  lastSeen,
  pumpOn: scene === 'pump',
  lastFeedTs: now - 3 * HOUR - 12 * MIN,
  cal,
};

// ---------- what AquaNode has been doing (oldest first) ----------
// Pinned to the clock, so they agree with the default schedule (feed 8:00 and 18:00, pump 15 min every hour).
let n = 0;
const at = (daysAgo, hhmm) => { const d = new Date(now); d.setDate(d.getDate() - daysAgo); const [h, m] = hhmm.split(':'); d.setHours(+h, +m, 0, 0); return d.getTime(); };
const ev = (ts, type, reason) => ({ id: `e${n++}`, ts, type, ...(reason ? { reason } : {}) });
const hourly = (daysAgo, from, to) => {
  const out = [];
  for (let h = from; h <= to; h++) { const t = at(daysAgo, `${h}:00`); out.push(ev(t, 'pump_on'), ev(t + 15 * MIN, 'pump_off')); }
  return out;
};
const events = [
  ev(at(2, '16:05'), 'boot'),
  ev(at(2, '16:20'), 'calibrated', 'turbidity'),
  ev(at(2, '16:34'), 'calibrated', 'ph 6.86'),
  ev(at(2, '16:41'), 'calibrated', 'ph 4.01'),
  ev(at(1, '8:00'), 'fed'),
  ...hourly(1, 15, 17),
  ev(at(1, '18:00'), 'feed_skipped', 'turbidity 63 NTU'),
  ...hourly(1, 19, 21),
  ev(at(0, '8:00'), 'fed'),
  ...hourly(0, 9, 11),
  ev(at(0, '12:10'), 'pump_on', 'manual'), ev(at(0, '12:16'), 'pump_off', 'manual'),
  ...hourly(0, 13, 23),
].filter((e) => e.ts < now - 2 * MIN);
status.lastFeedTs = at(0, '8:00') < now ? at(0, '8:00') : at(1, '8:00');
if (scene === 'pump') events.push(ev(now - 3 * MIN, 'pump_on', 'manual'));
if (scene === 'offline') events.push(ev(now - 43 * MIN, 'fed', 'manual'));
events.sort((a, b) => a.ts - b.ts);

let settings = structuredClone(DEFAULT_SETTINGS);

// ---------- tiny pub/sub ----------
const subs = { status: new Set(), latest: new Set(), settings: new Set(), readings: new Set(), events: new Set(), alerts: new Set() };
const data = {
  status: () => ({ ...status }),
  latest: () => ({ ...latest }),
  settings: () => structuredClone(settings),
  readings: () => [...readings],
  events: () => [...events],
  alerts: () => [],
};
const emit = (k) => subs[k].forEach((cb) => cb(data[k]()));
const sub = (k) => (cb) => { subs[k].add(cb); setTimeout(() => cb(data[k]()), 60); return () => subs[k].delete(cb); };

const pushEvent = (type, reason) => { events.push({ id: `e${n++}`, ts: Date.now(), type, ...(reason ? { reason } : {}) }); emit('events'); };

// An online device keeps reporting in, so the page never goes stale while it is open.
if (status.online) setInterval(() => { status.lastSeen = Date.now(); latest.ts = Date.now(); emit('status'); emit('latest'); }, 5000);

// "feed" and "skip" play the feeder animation a moment after the page settles.
if (scene === 'feed') setTimeout(() => { status.lastFeedTs = Date.now(); pushEvent('fed'); emit('status'); }, 2500);
if (scene === 'skip') setTimeout(() => pushEvent('feed_skipped', 'turbidity 74 NTU'), 2500);

// ---------- the transport API ----------
export const signIn = () => new Promise((_, reject) => setTimeout(() => reject({ code: 'auth/invalid-credential' }), 600));
export const signOut = () => location.reload();
export const onAuth = (cb) => { setTimeout(() => cb(scene === 'login' ? null : { email: 'team@aquanode.local' }), 30); return () => {}; };

export const subscribeStatus = sub('status');
export const subscribeLatest = sub('latest');
export const subscribeSettings = sub('settings');
export const subscribeReadings = (_n, cb) => sub('readings')(cb);
export const subscribeAlerts = (_n, cb) => sub('alerts')(cb);
export const subscribeEvents = (_n, cb) => sub('events')(cb);

export const saveSettings = async (next) => { settings = structuredClone(next); emit('settings'); };

const commands = new Map();   // id -> { row, listeners }
export function sendCommand(type, extra = {}) {
  const id = `c${Date.now()}`;
  const c = { row: { type, ts: Date.now(), status: 'pending', ...extra }, listeners: new Set() };
  commands.set(id, c);
  if (status.online) {
    setTimeout(() => {
      if (type === 'feed_now') { status.lastFeedTs = Date.now(); pushEvent('fed', 'manual'); emit('status'); }
      if (type === 'pump_on' || type === 'pump_off') { status.pumpOn = type === 'pump_on'; pushEvent(type, 'manual'); emit('status'); }
      c.row = { ...c.row, status: 'done', doneTs: Date.now() };
      c.listeners.forEach((cb) => cb(c.row));
    }, 1800);
  }
  return Object.assign(Promise.resolve(id), { id });
}
export const subscribeCommand = (id, cb) => {
  const c = commands.get(id);
  if (!c) { cb(null); return () => {}; }
  c.listeners.add(cb); cb(c.row);
  return () => c.listeners.delete(cb);
};
