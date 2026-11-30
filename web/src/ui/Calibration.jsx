// "Calibrate the sensors": step-by-step guides. The device measures and keeps each Calibration itself;
// this panel only starts a measurement (a Command) and shows what the device reports in status.cal.
import { useEffect, useRef, useState } from 'react';
import * as T from '../data/transport.js';
import { calSummary, COMMAND_WAIT_MS, PH_BUFFERS, validBuffer } from '../data/calibration.js';
import { since } from './words.js';

const TABS = [
  { key: 'clarity', label: 'Water clarity' },
  { key: 'ph', label: 'Acidity (pH)' },
  { key: 'feeder', label: 'Feeder' },
];

const when = (ts) => new Date(ts).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });

// Sends one Command and follows it to its result. phase: waiting | done | failed | expired | uncertain | timeout.
function useCommand(toast) {
  const [state, setState] = useState(null);
  const stop = useRef(() => {});
  const finish = (next) => { stop.current(); setState(next); };
  useEffect(() => () => stop.current(), []);
  const run = (type, extra = {}) => {
    stop.current();
    setState({ type, phase: 'waiting', ...extra });
    const sent = T.sendCommand(type, extra);
    const unsub = T.subscribeCommand(sent.id, (c) => {
      if (c && c.status !== 'pending') finish({ type, phase: c.status, reason: c.reason, ...extra });
    });
    const timer = setTimeout(() => finish({ type, phase: 'timeout', ...extra }), COMMAND_WAIT_MS);
    stop.current = () => { unsub(); clearTimeout(timer); stop.current = () => {}; };
    sent.catch(() => { finish(null); toast('Couldn’t reach the server. Check your internet connection.'); });
  };
  return [state, run, () => finish(null)];
}

function Result({ state, done }) {
  if (!state) return null;
  const text = {
    waiting: 'Measuring… keep the probe still.',
    done,
    failed: `Not saved: ${state.reason || 'AquaNode could not measure it'}.`,
    expired: 'AquaNode was offline too long, so the request was dropped. Try again once it is connected.',
    uncertain: 'AquaNode restarted while measuring. Check the result above, and measure again if it did not change.',
    timeout: 'AquaNode didn’t answer, so nothing was measured. Check that it’s online, then try again.',
  }[state.phase];
  const tone = state.phase === 'done' ? 'good' : state.phase === 'waiting' ? 'busy' : 'warn';
  return <p className={`cal-result tone-${tone}`} role="status">{text}</p>;
}

function Chip({ done, ts, label }) {
  return <span className={`cal-chip ${done ? 'is-done' : ''}`}>{done ? `${label} ${when(ts)}` : 'Not calibrated: using the factory guess'}</span>;
}

// Is the probe voltage steady? Last 3 readings within 0.01 V.
function steadiness(readings, key) {
  const vs = readings.filter((r) => r[key] != null).slice(-3).map((r) => r[key]);
  if (vs.length < 3) return null;
  return Math.max(...vs) - Math.min(...vs) <= 0.01;
}

function Live({ latest, now, children }) {
  return (
    <div className="cal-live" aria-live="polite">
      {latest ? <>{children} <span className="fine">checked {since(latest.ts, now)}</span></> : <span className="fine">No reading yet.</span>}
    </div>
  );
}

// ---------- Water clarity ----------
function Clarity({ cal, latest, online, now, toast }) {
  const [state, run] = useCommand(toast);
  const busy = state?.phase === 'waiting';
  return (
    <div className="cal-body">
      <Chip done={cal.done} ts={cal.ts} label="Calibrated" />
      <p className="cal-why">
        The clarity sensor shines a light through the water and measures how much gets across. Each sensor is a little different, so
        AquaNode learns what <em>clear</em> water looks like to your sensor and measures cloudiness from there.
      </p>
      <ol className="steps">
        <li>Fill a clean, clear glass with clean water. Bottled or filtered water is best; clear tap water is fine.</li>
        <li>Take the clarity probe out of the tank, rinse it, and stand it in the glass so the slot at its tip is fully under water. Tap it to shake off any bubbles.</li>
        <li>Keep the glass out of direct sunlight and wait about 30 seconds.</li>
        <li>Press <strong>Measure clear water</strong>. AquaNode saves this as its “perfectly clear” point.</li>
        <li>Put the probe back in the tank.</li>
      </ol>
      <Live latest={latest} now={now}>
        Sensor now: <strong>{latest?.turbidityNTU != null ? `${Math.round(latest.turbidityNTU)} NTU` : '—'}</strong>
        {latest?.turbidityV != null && <span className="fine"> ({latest.turbidityV.toFixed(3)} V)</span>}
      </Live>
      <div className="cal-actions">
        <button type="button" className="primary" disabled={!online || busy} onClick={() => run('cal_turbidity')}>
          {busy ? 'Measuring…' : 'Measure clear water'}
        </button>
        {cal.done && <button type="button" className="ghost small" disabled={!online || busy} onClick={() => run('cal_reset_turbidity')}>Undo: back to the factory guess</button>}
      </div>
      <Result state={state} done={state?.type === 'cal_reset_turbidity' ? 'Back to the factory guess.' : 'Saved. Clear water now reads close to 0 NTU.'} />
      {cal.done && cal.clearV != null && <p className="fine">Last calibration: clear water gave {cal.clearV.toFixed(3)} V.</p>}
    </div>
  );
}

// ---------- Acidity (pH) ----------
function Acidity({ cal, latest, readings, online, now, toast }) {
  const [state, run] = useCommand(toast);
  const [buffer, setBuffer] = useState(6.86);
  const [other, setOther] = useState('');
  const busy = state?.phase === 'waiting';
  const isOther = !PH_BUFFERS.includes(buffer);
  const value = isOther ? Number(other) : buffer;
  const usable = validBuffer(value) && (!isOther || other !== '');
  const steady = steadiness(readings, 'phV');
  const one = cal.points.length === 1;

  return (
    <div className="cal-body">
      <Chip done={cal.done} ts={cal.ts} label="Calibrated" />
      <div className="cal-need">
        <h4>What you need</h4>
        <p>
          <strong>Two pH buffer packets.</strong> A buffer is a liquid with an exact, known pH, which is what lets AquaNode correct its probe.
          They are sold as small powder packets for pH meters, usually labeled <strong>6.86</strong> and <strong>4.01</strong> (some sets say 7.00 and 4.00).
          Mix each packet with 250 ml of distilled water in its own clean cup, and label the cups.
        </p>
        <p className="fine">Tap water, vinegar or tank water won’t work, because their pH isn’t known exactly. You also need some distilled water to rinse the probe.
          No buffers? Skip this: AquaNode uses the typical values for this probe, which can be off by about half a pH.</p>
      </div>
      <ol className="steps">
        <li>Rinse the probe with distilled water. Dab it dry; don’t wipe the glass bulb.</li>
        <li>Put the probe in the <strong>6.86</strong> buffer and wait until the voltage below says <em>steady</em> (about a minute).</li>
        <li>Pick the pH printed on that packet and press <strong>Measure this buffer</strong>.</li>
        <li>Rinse the probe again, move it to the <strong>4.01</strong> buffer, wait for <em>steady</em>, pick 4.01 and measure.</li>
        <li>Rinse the probe and put it back in the tank.</li>
      </ol>
      <p className="fine">While the probe is in a buffer, AquaNode shows that buffer’s pH and may warn that acidity is out of range. That’s expected.</p>
      <Live latest={latest} now={now}>
        Probe voltage now: <strong>{latest?.phV != null ? `${latest.phV.toFixed(3)} V` : '—'}</strong>
        {steady != null && <span className={`steady ${steady ? 'is-steady' : ''}`}>{steady ? 'steady' : 'still changing'}</span>}
      </Live>
      <div className="cal-pick">
        <span>Buffer on the packet:</span>
        <span className="segmented" role="radiogroup" aria-label="Buffer pH">
          {PH_BUFFERS.map((b) => (
            <button type="button" role="radio" key={b} aria-checked={buffer === b} className={buffer === b ? 'is-on' : ''} onClick={() => setBuffer(b)}>{b.toFixed(2)}</button>
          ))}
          <button type="button" role="radio" aria-checked={isOther} className={isOther ? 'is-on' : ''} onClick={() => setBuffer(null)}>Other</button>
        </span>
        {isOther && <input className="inline-num" type="number" inputMode="decimal" step="0.01" min="1" max="13" style={{ width: '5ch' }} aria-label="Buffer pH" value={other} onChange={(e) => setOther(e.target.value)} />}
      </div>
      <div className="cal-actions">
        <button type="button" className="primary" disabled={!online || busy || !usable} onClick={() => run('cal_ph', { buffer: value })}>
          {busy ? 'Measuring…' : `Measure this buffer${usable ? ` (pH ${value.toFixed(2)})` : ''}`}
        </button>
        {cal.done && <button type="button" className="ghost small" disabled={!online || busy} onClick={() => run('cal_reset_ph')}>Start over: back to the factory guess</button>}
      </div>
      <Result state={state} done={state?.type === 'cal_reset_ph' ? 'Back to the factory guess.' : one ? `Saved pH ${state?.buffer?.toFixed(2)}. Now measure a second buffer to finish.` : `Saved pH ${state?.buffer?.toFixed(2)}. AquaNode now reads pH with your probe’s own line.`} />
      {cal.points.length > 0 && (
        <div className="cal-points">
          <h4>Measured buffers</h4>
          <ul>
            {cal.points.map((p) => <li key={p.buffer}>pH {Number(p.buffer).toFixed(2)} gave {Number(p.v).toFixed(3)} V <span className="fine">({when(p.ts)})</span></li>)}
          </ul>
          <p className="fine">
            {one ? 'One buffer fixes most of the error. A second one also corrects how fast the probe’s voltage changes with pH.'
              : `AquaNode now reads pH = ${cal.slope.toFixed(2)} × volts + ${cal.offset.toFixed(2)}.`}
          </p>
        </div>
      )}
    </div>
  );
}

// ---------- Feeder ----------
function Feeder({ settings, online, toast }) {
  const [state, run] = useCommand(toast);
  const busy = state?.phase === 'waiting';
  const spin = settings.feed?.spinSec ?? [3, 3, 3];
  const names = ['small', 'medium', 'large'];
  const portion = names[(settings.feed?.portion ?? 2) - 1] ?? 'medium';
  return (
    <div className="cal-body">
      <p className="cal-why">
        The feeder turns a screw that pushes food out. A portion is how long it turns: now {spin.map((s, i) => `${s} s for ${names[i]}`).join(', ')}.
        Food size and how full the box is both change how much falls, so check it with your own food.
      </p>
      <ol className="steps">
        <li>Fill the food box at least half way. Put a small dish or a sheet of paper under the feeder.</li>
        <li>Press <strong>Feed one portion now</strong> (a {portion} portion, the one picked under Feeding below).</li>
        <li>Look at what fell. About as much as your fish finish in 2 minutes is right.</li>
        <li>Too much or too little? Change the seconds for that portion under <strong>Feeding</strong> below, save, and test again.</li>
        <li>If the feeder slowly keeps turning when it should be still, change the <strong>stop pulse</strong> under Feeding by 10 at a time (1490, 1510…) until it stays still.</li>
      </ol>
      <div className="cal-actions">
        <button type="button" className="primary" disabled={!online || busy} onClick={() => run('feed_now')}>{busy ? 'Feeding…' : 'Feed one portion now'}</button>
      </div>
      <Result state={state} done="Done. Check how much fell." />
    </div>
  );
}

export function Calibration({ status, latest, readings, settings, online, now, toast }) {
  const [open, setOpen] = useState(false);   // closed by default: calibration is done once, then rarely
  const [tab, setTab] = useState('clarity');
  const sum = calSummary(status?.cal);
  const deviceKnowsCal = status?.cal != null;
  const short = (c) => (c.done ? `calibrated ${new Date(c.ts).toLocaleDateString([], { month: 'short', day: 'numeric' })}` : 'factory guess');
  return (
    <section className={`panel calibrate ${open ? 'is-open' : ''}`} aria-labelledby="cal-title">
      <h2 id="cal-title" className="cal-toggle-h">
        <button type="button" className="cal-toggle" aria-expanded={open} aria-controls="cal-content" onClick={() => setOpen(!open)}>
          <span>Calibrate the sensors</span>
          <span className="cal-toggle-sum">Clarity: {short(sum.turbidity)} · Acidity: {short(sum.ph)}</span>
          <span className="cal-chevron" aria-hidden="true" />
        </button>
      </h2>
      {open && <div id="cal-content">
      <div className="panel-head cal-head">
        <div className="tabs" role="tablist" aria-label="Choose what to calibrate" onKeyDown={(e) => {
          if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
          const i = TABS.findIndex((x) => x.key === tab);
          const n = TABS[(i + (e.key === 'ArrowRight' ? 1 : TABS.length - 1)) % TABS.length];
          setTab(n.key);
          e.currentTarget.querySelector(`[data-k="${n.key}"]`)?.focus();
        }}>
          {TABS.map((x) => (
            <button key={x.key} data-k={x.key} id={`cal-tab-${x.key}`} tabIndex={tab === x.key ? 0 : -1} role="tab" aria-selected={tab === x.key} aria-controls="cal-panel" className={tab === x.key ? 'is-on' : ''} onClick={() => setTab(x.key)}>{x.label}</button>
          ))}
        </div>
      </div>
      <p className="hint">Do this when you set AquaNode up, then about once a month, or whenever a reading looks wrong. AquaNode measures and remembers the result itself, so it keeps working without internet.</p>
      {!online && <p className="actions-note">AquaNode is offline. You can read the guides, but measuring needs it connected.</p>}
      {online && !deviceKnowsCal && <p className="actions-note">This AquaNode’s firmware is too old to calibrate from here. Update it, or use “cal turbidity” in the Serial Monitor.</p>}
      <div id="cal-panel" role="tabpanel" aria-labelledby={`cal-tab-${tab}`}>
        {tab === 'clarity' && <Clarity cal={sum.turbidity} latest={latest} online={online && deviceKnowsCal} now={now} toast={toast} />}
        {tab === 'ph' && <Acidity cal={sum.ph} latest={latest} readings={readings} online={online && deviceKnowsCal} now={now} toast={toast} />}
        {tab === 'feeder' && <Feeder settings={settings} online={online} toast={toast} />}
      </div>
      </div>}
    </section>
  );
}
