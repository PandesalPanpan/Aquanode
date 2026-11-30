// Unit checks for the Calibration rules and feeder-tuning limits shared by the Dashboard and the simulator.
// The firmware has the same rules in C++ (firmware/include/ph_fit.h); wokwi/calibration.test.yaml checks those.
// Usage: node calibration-test.mjs   (no emulators or hardware needed)
import assert from 'node:assert/strict';
import { addPhPoint, calSummary, phFit, phSlotFor, validBuffer, DEFAULT_PH } from '../web/src/data/calibration.js';
import { cleanSpinSec, cleanStopUs, DEFAULT_SETTINGS, mergeSettings } from '../web/src/data/defaults.js';

let n = 0;
const check = (fn) => { fn(); n++; };
const close = (a, b, tol = 1e-3) => assert.ok(Math.abs(a - b) < tol, `${a} is not close to ${b}`);

// A PH-4502C-like probe: pH = -5.7 * V + 21.34  ->  V = (21.34 - pH) / 5.7
const volts = (ph, slope = -5.7, offset = 21.34) => (ph - offset) / slope;

check(() => {   // one buffer: default slope, line moved through the point
  const fit = phFit([{ buffer: 6.86, v: 2.6 }]);
  close(fit.slope, DEFAULT_PH.slope);
  close(fit.slope * 2.6 + fit.offset, 6.86);
});
check(() => {   // two buffers: the exact line through both
  const fit = phFit([{ buffer: 6.86, v: volts(6.86, -6.1, 22.5) }, { buffer: 4.01, v: volts(4.01, -6.1, 22.5) }]);
  close(fit.slope, -6.1); close(fit.offset, 22.5);
});
check(() => assert.match(phFit([{ buffer: 6.86, v: 2.5 }, { buffer: 4.01, v: 2.52 }]).error, /same voltage/));
check(() => assert.match(phFit([{ buffer: 6.86, v: 3.0 }, { buffer: 4.01, v: 2.5 }]).error, /opposite/));
check(() => assert.match(phFit([{ buffer: 6.86, v: 2.5 }, { buffer: 4.01, v: 2.56 }]).error, /too far from a normal pH probe/));  // slope -47
check(() => assert.match(phFit([{ buffer: 6.86, v: 2.5 }, { buffer: 4.01, v: 4.4 }]).error, /too far from a normal pH probe/));   // slope -1.5
check(() => assert.match(phFit([]).error, /no buffer/));

check(() => {   // slot rules: same buffer replaces, new buffer fills, third replaces the older
  const pts = [{ buffer: 6.86, v: 2.5, ts: 1 }, { buffer: 4.01, v: 3.0, ts: 2 }];
  assert.equal(phSlotFor([], 6.86), 0);
  assert.equal(phSlotFor(pts.slice(0, 1), 4.01), 1);
  assert.equal(phSlotFor(pts, 7.0), 0);   // 7.00 counts as the 6.86 cup measured again
  assert.equal(phSlotFor(pts, 4.0), 1);
  assert.equal(phSlotFor(pts, 9.18), 0);  // older point (ts 1)
});
check(() => {   // addPhPoint: full flow, and a refused fit leaves nothing changed
  let cal = addPhPoint(null, 6.86, volts(6.86), 10);
  assert.equal(cal.points.length, 1);
  cal = addPhPoint(cal, 4.01, volts(4.01), 20);
  close(cal.slope, -5.7); close(cal.offset, 21.34); assert.equal(cal.ts, 20);
  const refused = addPhPoint(cal, 9.18, volts(4.01), 30);   // replaces 6.86 with the 4.01 voltage
  assert.ok(refused.error);
  assert.equal(cal.points.length, 2);
  assert.match(addPhPoint(cal, 20, 2.5).error, /buffer packet/);
  assert.match(addPhPoint(cal, undefined, 2.5).error, /buffer packet/);
});
check(() => {
  assert.ok(validBuffer(4.01) && validBuffer(1) && validBuffer(13));
  assert.ok(!validBuffer(0.5) && !validBuffer(14) && !validBuffer('7') && !validBuffer(NaN) && !validBuffer(null));
});
check(() => {   // summary of what the device reported
  const none = calSummary(undefined);
  assert.equal(none.turbidity.done, false); assert.equal(none.ph.done, false); close(none.ph.slope, -5.7);
  const s = calSummary({ turbidity: { offsetV: 0.08, clearV: 4.12, ts: 5 }, ph: { slope: -6, offset: 22, ts: 9, points: [{ buffer: 4.01 }, { buffer: 6.86 }] } });
  assert.equal(s.turbidity.done, true); assert.equal(s.turbidity.clearV, 4.12);
  assert.deepEqual(s.ph.points.map((p) => p.buffer), [6.86, 4.01]);
});

// Feeder tuning limits (firmware: SPIN_MS_MIN/MAX, STOP_US_MIN/MAX in config.h)
check(() => {
  assert.deepEqual(cleanSpinSec([3, 1.25, 30]), [3, 1.3, 20]);
  assert.deepEqual(cleanSpinSec([0, -1, '2']), [0.3, 0.3, 2]);
  assert.deepEqual(cleanSpinSec(null), [3, 3, 3]);
  assert.deepEqual(cleanSpinSec([null, '', 'x']), [3, 3, 3]);
  assert.equal(cleanStopUs(1480.4), 1480); assert.equal(cleanStopUs(1000), 1400); assert.equal(cleanStopUs(9999), 1600); assert.equal(cleanStopUs(''), 1500);
});
check(() => {   // old Settings without feeder tuning still get the defaults
  const merged = mergeSettings({ feed: { portion: 1 } });
  assert.deepEqual(merged.feed.spinSec, DEFAULT_SETTINGS.feed.spinSec);
  assert.equal(merged.feed.stopUs, 1500);
});

console.log(`PASS  ${n} calibration and feeder-tuning checks`);
