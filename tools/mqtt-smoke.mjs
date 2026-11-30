import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { on, once } from 'node:events';
import { createServer } from 'node:net';
import { fileURLToPath } from 'node:url';
import { setTimeout as sleep } from 'node:timers/promises';
import { Aedes } from 'aedes';
import { deleteApp } from 'firebase/app';
import { get, goOffline, push, ref } from 'firebase/database';
import { openDatabase } from './firebase-client.mjs';
import { BASE, COMMAND_MAX_AGE_MS, connectMqtt, subscribe } from './mqtt-device.mjs';

if (!process.env.FIREBASE_AUTH_EMULATOR_HOST || !process.env.FIREBASE_DATABASE_EMULATOR_HOST) {
  throw new Error('Run this test under Firebase emulators:exec --project demo-aquanode --only auth,database');
}

const broker = await Aedes.createBroker();
const server = createServer(broker.handle);
server.listen(0, '127.0.0.1');
await once(server, 'listening');
process.env.AQUANODE_MQTT_URL = 'mqtt://127.0.0.1:' + server.address().port;
Object.assign(process.env, {
  AQUANODE_EMAIL: 'bridge@example.test',
  AQUANODE_PASSWORD: 'emu-bridge-password',
  AQUANODE_TEAM_EMAIL: 'team@example.test',
  AQUANODE_TEAM_PASSWORD: 'emu-team-password',
});

const children = [];
let db;
let client;

function start(script, stdout = 'inherit') {
  const child = spawn(process.execPath, [fileURLToPath(new URL(script, import.meta.url))], {
    stdio: ['ignore', stdout, 'inherit'],
    env: process.env,
  });
  children.push(child);
  return child;
}

async function waitFor(description, check, ms = 10000) {
  const deadline = Date.now() + ms;
  while (Date.now() < deadline) {
    const result = await check();
    if (result) return result;
    await sleep(125);
  }
  throw new Error('Timed out waiting for ' + description);
}

try {
  db = await openDatabase(process.env.AQUANODE_TEAM_EMAIL, process.env.AQUANODE_TEAM_PASSWORD);
  const path = (name) => ref(db, BASE + name);
  const manualFeeds = async () => Object.values((await get(path('events'))).val() || {})
    .filter((event) => event.type === 'fed' && event.reason === 'manual').length;

  const bridge = start('./mqtt-bridge.mjs', 'pipe');
  let bridgeOutput = '';
  bridge.stdout.on('data', (chunk) => {
    process.stdout.write(chunk);
    bridgeOutput += chunk;
  });
  await waitFor('bridge subscription', () => bridgeOutput.includes('[bridge] connected'));
  bridge.stdout.removeAllListeners('data');
  bridge.stdout.pipe(process.stdout, { end: false });
  start('./fake-device.mjs');
  await waitFor('simulated data in Firebase', async () => {
    const [status, latest] = await Promise.all([get(path('status')), get(path('latest'))]);
    return status.val()?.fw === 'fake-0.2-mqtt' && latest.exists();
  });
  const smoke = start('./smoke-test.mjs');
  const [code] = await once(smoke, 'exit');
  assert.equal(code, 0, 'Dashboard API smoke test');

  const feedsBefore = await manualFeeds();
  client = connectMqtt('smoke');
  await once(client, 'connect');
  await subscribe(client, ['command-results']);
  async function publishAndWait(command, status) {
    const ack = (async () => {
      for await (const [, body] of on(client, 'message', { signal: AbortSignal.timeout(5000) })) {
        const reply = JSON.parse(body);
        if (reply.id === command.id) return reply.status;
      }
    })();
    await client.publishAsync(BASE + 'commands', JSON.stringify(command), { qos: 1 });
    assert.equal(await ack, status);
  }

  const ts = Date.now();
  const row = await push(path('commands'), { type: 'feed_now', ts, status: 'pending' });
  await waitFor('Feed Now acknowledgment in Firebase', async () => (await get(row)).val()?.status === 'done');
  await publishAndWait({ id: row.key, type: 'feed_now', ts }, 'done');
  assert.equal(await manualFeeds(), feedsBefore + 1);
  console.log('PASS  duplicate MQTT Feed Now has one feed event');

  const staleTs = Date.now() - COMMAND_MAX_AGE_MS - 1000;
  const stale = await push(path('commands'), { type: 'feed_now', ts: staleTs, status: 'pending' });
  await waitFor('expired Command in Firebase', async () => (await get(stale)).val()?.status === 'expired');
  await publishAndWait({ id: stale.key, type: 'feed_now', ts: staleTs }, 'expired');
  assert.equal(await manualFeeds(), feedsBefore + 1);
  console.log('PASS  stale Feed Now expires in the bridge and at the device');

  // ---- Calibration: Dashboard Command -> bridge -> device measures -> result + status.cal in Firebase ----
  async function command(type, extra = {}) {
    const row = await push(path('commands'), { type, ts: Date.now(), status: 'pending', ...extra });
    return waitFor(type + ' result', async () => {
      const c = (await get(row)).val();
      return c?.status !== 'pending' && c;
    });
  }
  const cal = async () => (await get(path('status'))).val()?.cal;

  let result = await command('cal_turbidity');
  assert.equal(result.status, 'done');
  await waitFor('turbidity calibration in status', async () => (await cal())?.turbidity?.ts);
  assert.equal((await cal()).turbidity.clearV, 4.12);
  console.log('PASS  clear-water turbidity calibration is measured and reported');

  result = await command('cal_ph', { buffer: 6.86 });
  assert.equal(result.status, 'done');
  await waitFor('first pH buffer in status', async () => (await cal())?.ph?.points?.length === 1);
  result = await command('cal_ph', { buffer: 4.01 });
  assert.equal(result.status, 'done');
  await waitFor('second pH buffer in status', async () => (await cal())?.ph?.points?.length === 2);
  const { slope, offset } = (await cal()).ph;
  assert.ok(Math.abs(slope - -5.9) < 0.2, `fitted slope ${slope} is close to the simulated probe's -5.9`);
  assert.ok(Math.abs(offset - 22.0) < 0.6, `fitted offset ${offset} is close to 22.0`);
  console.log(`PASS  two-buffer pH calibration fits the probe (slope ${slope.toFixed(2)}, offset ${offset.toFixed(2)})`);

  await waitFor('a reading using the new pH line', async () => {
    const latest = (await get(path('latest'))).val();
    return latest?.phV != null && Math.abs(latest.ph - (slope * latest.phV + offset)) < 0.02;
  }, 25000);
  console.log('PASS  Readings carry the pH probe voltage and use the new calibration');

  result = await command('cal_ph');
  assert.equal(result.status, 'failed');
  assert.match(result.reason, /buffer packet/);
  result = await command('cal_ph', { buffer: 'seven' });
  assert.equal(result.status, 'failed');
  console.log('PASS  cal_ph without a usable buffer value is refused with a reason');

  result = await command('cal_ph', { buffer: 9.18 });
  assert.equal(result.status, 'done');
  assert.equal((await cal()).ph.points.length, 2, 'a third buffer replaces the older point (6.86)');
  assert.deepEqual((await cal()).ph.points.map((p) => p.buffer).sort(), [4.01, 9.18]);
  console.log('PASS  a third buffer replaces the older point');

  const calEvents = Object.values((await get(path('events'))).val() || {}).filter((e) => e.type === 'calibrated');
  assert.ok(calEvents.some((e) => e.reason === 'turbidity') && calEvents.some((e) => e.reason === 'ph 6.86'));
  console.log('PASS  calibrations show up in the event timeline');

  result = await command('cal_reset_ph');
  assert.equal(result.status, 'done');
  await waitFor('pH calibration reset', async () => !(await cal())?.ph?.ts);
  result = await command('cal_reset_turbidity');
  assert.equal(result.status, 'done');
  await waitFor('turbidity calibration reset', async () => !(await cal())?.turbidity?.ts);
  console.log('PASS  resets go back to the factory values');

  // A device whose status has no cal (old firmware) must not keep the previous device's Calibration.
  await client.publishAsync(BASE + 'status', JSON.stringify({ online: true, lastSeen: Date.now() + 1000, pumpOn: false, fw: 'old' }), { qos: 1 });
  await waitFor('status without cal', async () => { const s = (await get(path('status'))).val(); return s?.fw === 'old' && s.cal === undefined; });
  await waitFor('simulator status again', async () => (await get(path('status'))).val()?.cal != null);
  console.log('PASS  a status without cal (old firmware) clears the Calibration shown on the Dashboard');

  // A calibration that waited too long (device offline) must expire, not measure later with the probe elsewhere.
  const lateTs = Date.now() - 40_000;
  const late = await push(path('commands'), { type: 'cal_turbidity', ts: lateTs, status: 'pending' });
  await waitFor('late calibration expired by the bridge', async () => (await get(late)).val()?.status === 'expired');
  await publishAndWait({ id: late.key, type: 'cal_turbidity', ts: lateTs }, 'expired');
  assert.ok(!(await cal())?.turbidity?.ts, 'the late calibration did not measure');
  const lateFeed = await command('feed_now', { ts: Date.now() - 40_000 });
  assert.equal(lateFeed.status, 'done', 'feed/pump Commands keep their 5-minute window');
  console.log('PASS  calibration Commands older than 25 s expire (bridge and device); Feed Now still has 5 minutes');

  result = await command('cal_everything');
  assert.equal(result.status, 'failed');
  console.log('PASS  unknown Command types are refused by the bridge');
} finally {
  if (client) await client.endAsync();
  if (db) {
    goOffline(db);
    await deleteApp(db.app);
  }
  for (const child of children) {
    if (child.exitCode === null && child.signalCode === null) child.kill();
  }
  await new Promise((resolve) => broker.close(resolve));
  await new Promise((resolve) => server.close(resolve));
}

// The Firebase SDK can keep background timers alive after the emulated clients close.
process.exit(0);
