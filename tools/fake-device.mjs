// Fake ESP32: simulates AquaNode firmware so the Dashboard can be built and tested without hardware.
// Usage: set AQUANODE_MQTT_URL and broker credentials, then npm run fake
// Options: $env:SIM_FAST="1"  -> pump minutes run as seconds (quick demo);  $env:SIM_CLOUDY="1" -> start with cloudy water
// Keys while running:  c = toggle cloudy water (to demo the Skip-Feed Rule)   f = force a scheduled feed now   q = quit
import { randomBytes } from 'node:crypto';
import { once } from 'node:events';
import { DEVICE_ID, DEFAULT_SETTINGS, METRICS, outOfRange, mergeSettings, cleanIntervalSec } from '../web/src/data/defaults.js';
import { DEFAULT_PH, addPhPoint } from '../web/src/data/calibration.js';
import { BASE, COMMAND_TYPES, connectMqtt, expired, subscribe, validId } from './mqtt-device.mjs';

const FAST = process.env.SIM_FAST === '1';
const MIN = FAST ? 1000 : 60_000;
const client = connectMqtt('simulator');
const bootId = randomBytes(8).toString('hex');
let sequence = 0;
const log = (...a) => console.log(new Date().toLocaleTimeString(), ...a);

function publish(topic, data) {
  if (!client.connected) return;
  return client.publishAsync(BASE + topic, JSON.stringify(data), { qos: 1 });
}

const sampleId = () => bootId + (++sequence).toString(16);
const event = (type, extra = {}) => {
  log('event:', type, extra.reason ?? '');
  return publish('events', { id: sampleId(), type, ts: Date.now(), ...extra });
};

let settings = DEFAULT_SETTINGS;
let readingTimer;
// Calibration, kept by the "device" like the firmware does (ts missing = factory values).
const FACTORY_CAL = () => ({ turbidity: { offsetV: 0 }, ph: { ...DEFAULT_PH, points: [] } });
const status = { online: true, pumpOn: false, lastFeedTs: null, fw: 'fake-0.2-mqtt', cal: FACTORY_CAL() };
const pushStatus = () => publish('status', { ...status, lastSeen: Date.now() });
// ---- Simulated water ----
let cloudy = process.env.SIM_CLOUDY === '1';   // SIM_CLOUDY=1 starts with cloudy water (clear-water calibration is refused)
const water = { ph: 7.2, tempC: 25.5, turbidityNTU: 12 };
const drift = (v, target, noise, pull = 0.05) => v + (target - v) * pull + (Math.random() - 0.5) * noise;
function sample() {
  water.ph = drift(water.ph, 7.2, 0.08);
  water.tempC = drift(water.tempC, 25.5, 0.15);
  water.turbidityNTU = Math.max(0, drift(water.turbidityNTU, cloudy ? 120 : 12, 3, cloudy ? 0.3 : 0.1));
  // SEN0189-style: voltage falls as turbidity rises (rough, for realism only)
  const turbidityV = +(4.2 - water.turbidityNTU / 1000).toFixed(3);
  // The pH module's voltage for this pH with a slightly-off probe, so calibrating changes something.
  const phV = +(probeVolts(water.ph)).toFixed(3);
  const { slope, offset } = status.cal.ph;
  return { ph: +(slope * phV + offset).toFixed(2), phV, tempC: +water.tempC.toFixed(2), turbidityNTU: +water.turbidityNTU.toFixed(1), turbidityV, ts: Date.now() };
}

// ---- Readings + Alerts ----
const alerted = {};
async function takeReading() {
  const rd = sample();
  await publish('readings', { id: sampleId(), ...rd });
  await pushStatus();
  for (const { key } of METRICS) {
    const out = outOfRange(key, rd[key], settings.safe);
    if (out && !alerted[key]) {
      const range = settings.safe[key];
      await publish('alerts', { id: sampleId(), metric: key, value: rd[key], min: range.min ?? null, max: range.max ?? null, ts: rd.ts });
      log(`ALERT ${key}=${rd[key]} (${out})`);
    }
    alerted[key] = !!out;
  }
}
// Same limits as the firmware: whole seconds, 2..3600. Only restarts the timer when the interval changes,
// so saving other Settings doesn't push the next Reading back.
let intervalSec = 0;
function scheduleReadings() {
  const next = cleanIntervalSec(settings.readingIntervalSec);
  if (next === intervalSec) return;
  intervalSec = next;
  clearInterval(readingTimer);
  readingTimer = setInterval(() => takeReading().catch((e) => log('reading failed', e.message)), intervalSec * 1000);
  log(`reading every ${intervalSec}s`);
}

// ---- Pump (timer cycle + manual override) ----
let phaseEnd = Date.now();
async function setPump(on, why) {
  status.pumpOn = on;
  const p = settings.pump;
  phaseEnd = Date.now() + (on ? p.onMin : p.offMin) * MIN;
  await pushStatus();
  await event(on ? 'pump_on' : 'pump_off', { reason: why });
}
let feeding = false;   // the pump and the feeder never run together (same rule as the firmware)
setInterval(() => {
  if (feeding) return;
  if (!settings.pump.enabled) { if (status.pumpOn) setPump(false, 'pump disabled').catch(report); return; }
  if (Date.now() >= phaseEnd) setPump(!status.pumpOn, 'timer').catch(report);
}, 1000);

// ---- Feeder (schedule + Skip-Feed Rule) ----
async function feed(reason) {
  feeding = true;
  try {
    // A running pump pauses for the feed and resumes with the ON time it had left, like the firmware.
    const pausePump = status.pumpOn;
    const onLeft = Math.max(phaseEnd - Date.now(), 0);
    if (pausePump) {
      status.pumpOn = false;
      await pushStatus();
      await event('pump_off', { reason: 'feeding' });
    }
    const portion = settings.feed.portion ?? 2;
    const spinSec = settings.feed.spinSec?.[portion - 1] ?? 3;
    log(`feeder portion ${portion}: spin ${spinSec} s`);
    await new Promise((r) => setTimeout(r, spinSec * 1000));
    status.lastFeedTs = Date.now();
    await event('fed', { reason });
    if (pausePump && settings.pump.enabled) {
      status.pumpOn = true;
      phaseEnd = Date.now() + onLeft;
      await event('pump_on', { reason: 'after feeding' });
    }
    await pushStatus();
  } finally {
    feeding = false;
  }
}
async function scheduledFeed(slot) {
  const f = settings.feed;
  const turb = water.turbidityNTU, max = settings.safe.turbidityNTU?.max;
  if (f.skipIfTurbid && max != null && turb > max) {
    return event('feed_skipped', { reason: `turbidity ${turb.toFixed(0)} NTU > ${max} at ${slot}` });
  }
  return feed(`schedule ${slot}`);
}
let lastSlot = '';
setInterval(() => {
  if (!settings.feed.enabled) return;
  const now = new Date();
  const hhmm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  const key = `${now.toDateString()} ${hhmm}`;
  if (settings.feed.times?.includes(hhmm) && key !== lastSlot) { lastSlot = key; scheduledFeed(hhmm).catch(report); }
}, 1000);

// ---- Calibration Commands (same rules and wording as the firmware) ----
// The simulated probe: true line pH = -5.9 * V + 22.0, so the factory guess reads about 0.1 pH off.
const probeVolts = (ph) => (ph - 22.0) / -5.9 + (Math.random() - 0.5) * 0.004;
const CLEAR_WATER_V = 4.12;  // what the simulated turbidity probe gives in clear water

async function calibrate(type, buffer) {
  const cal = structuredClone(status.cal);
  let event;
  if (type === 'cal_turbidity') {
    if (cloudy) return 'the sensor reads 2.10 V, too low for clear water: check that the probe is in clean water and plugged in';
    cal.turbidity = { offsetV: +(4.2 - CLEAR_WATER_V).toFixed(3), clearV: CLEAR_WATER_V, ts: Date.now() };
    event = ['calibrated', 'turbidity'];
  } else if (type === 'cal_ph') {
    const next = addPhPoint(cal.ph, buffer, +probeVolts(buffer).toFixed(3));
    if (next.error) return next.error;
    cal.ph = next;
    event = ['calibrated', 'ph ' + buffer.toFixed(2)];
  } else if (type === 'cal_reset_turbidity') {
    cal.turbidity = FACTORY_CAL().turbidity;
    event = ['calibration_reset', 'turbidity'];
  } else {
    cal.ph = FACTORY_CAL().ph;
    event = ['calibration_reset', 'ph'];
  }
  status.cal = cal;
  await event_(...event);
  await pushStatus();
  return '';
}
const event_ = (type, reason) => event(type, { reason });

const handled = new Map();

// Commands run one at a time, in order, like the firmware's queue: a pump Command waits for a feed to finish.
let commandQueue = Promise.resolve();
function handleCommand(command) {
  const run = commandQueue.then(() => runCommand(command));
  commandQueue = run.catch(() => {});
  return run;
}
async function runCommand({ id, type, ts, buffer }) {
  if (!validId(id) || !COMMAND_TYPES.has(type)) return;
  for (const [key, entry] of handled) {
    if (expired(entry.ts)) handled.delete(key);
  }
  let command = handled.get(id);
  if (!command) {
    command = { ts, result: executeCommand(type, ts, buffer) };
    handled.set(id, command);
  }
  const { status: result, reason } = await command.result;
  await publish('command-results', { id, status: result, doneTs: Date.now(), ...(reason && { reason }) });
}

async function executeCommand(type, ts, buffer) {
  if (expired(ts, Date.now(), type)) return { status: 'expired' };
  log('command:', type, buffer ?? '');
  try {
    if (type === 'pump_on') await setPump(true, 'manual');
    else if (type === 'pump_off') await setPump(false, 'manual');
    else if (type === 'feed_now') await feed('manual');
    else {
      const reason = await calibrate(type, buffer);
      if (reason) { log('calibration refused:', reason); return { status: 'failed', reason }; }
    }
    return { status: 'done' };
  } catch (error) {
    report(error);
    return { status: 'uncertain' };
  }
}

function report(error) {
  log(error.message);
}

async function handleMessage(topic, message) {
  const payload = JSON.parse(message);
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return;
  if (topic === BASE + 'settings') {
    settings = mergeSettings(payload);
    log('settings applied');
    scheduleReadings();
  } else if (topic === BASE + 'commands') {
    await handleCommand(payload);
  }
}

client.on('message', (topic, message) => handleMessage(topic, message).catch(report));
client.on('connect', () => subscribe(client, ['settings', 'commands']).catch(report));
await once(client, 'connect');
await event('boot');
await takeReading();
scheduleReadings();
log('Fake ' + DEVICE_ID + ' running. Keys: c=cloudy  f=scheduled feed now  q=quit');
// ---- Keyboard controls ----
if (process.stdin.isTTY) {
  process.stdin.setRawMode(true);
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', async (k) => {
    if (k === 'c') { cloudy = !cloudy; log(`water is now ${cloudy ? 'CLOUDY' : 'clear'}`); }
    if (k === 'f') scheduledFeed('manual-test').catch(report);
    if (k === 'q' || k === '\u0003') {
      await client.endAsync();

      process.exit(0);
    }
  });
}
