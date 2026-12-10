// Takes the report screenshots on the Android emulator's Chrome (Pixel 8, 1080x2400).
//
// Before running:
//   1. Emulator booted (Android Studio > Device Manager, or  emulator -avd <name>).
//   2. npx vite build --config shots/vite.config.js && npx vite preview --config shots/vite.config.js
//   3. adb reverse tcp:5198 tcp:5198
//      adb forward tcp:9222 localabstract:chrome_devtools_remote
//   4. Chrome open on the emulator (any tab).
// Then:  node shots/capture-android.mjs   ->  shots/out/raw/*.png  (status bar + app + navigation bar, separately)
//
// The page is sized to what the installed Home Screen app gets (the screen minus the status and navigation bars)
// and captured by the emulator's own Chrome. The status and navigation bars are cut from a real emulator screenshot
// in demo mode (fixed clock, full battery and signal). The app has no installed-mode-only CSS, so this matches the
// installed app, which the emulator can't install without a signed-in Google account.
import { execFileSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const ADB = process.env.ADB || 'Y:/Android/Sdk/platform-tools/adb.exe';
const BASE = 'http://localhost:5198/';
const OUT = new URL('./out/raw/', import.meta.url);
mkdirSync(OUT, { recursive: true });

const SCREEN = { w: 1080, h: 2400, status: 132, nav: 63 };
const CSS_W = 412;
const DPR = SCREEN.w / CSS_W;
const CSS_H = Math.round((SCREEN.h - SCREEN.status - SCREEN.nav) / DPR);

const adb = (...args) => execFileSync(ADB, args, { maxBuffer: 64 * 1024 * 1024, env: { ...process.env, MSYS_NO_PATHCONV: '1' } });
const demo = (command, extra = []) => adb('shell', 'am', 'broadcast', '-a', 'com.android.systemui.demo', '-e', 'command', command, ...extra);

// ---------- what each frame shows ----------
// scroll: CSS selector to bring to the top (minus a little), or null for the top of the page.
// act: runs in Node with the Playwright page, before the screenshot.
const FRAMES = [
  { name: '01-sign-in', scene: 'login' },
  { name: '02-home-healthy', scene: 'good' },
  { name: '03-controls-pump-running', scene: 'pump', scroll: '.actions', align: 'bottom', offset: 20 },
  { name: '04-feeding', scene: 'feed', wait: 2200 },
  { name: '05-feeding-skipped', scene: 'skip', wait: 1800 },
  { name: '06-needs-attention', scene: 'alert' },
  { name: '07-offline', scene: 'offline' },
  { name: '08-water-over-time', scene: 'good', scroll: '.history' },
  { name: '09-activity', scene: 'good', scroll: '.timeline' },
  { name: '10-settings', scene: 'good', scroll: '.settings' },
  {
    name: '11-calibration', scene: 'good', scroll: '.calibrate',
    act: async (page) => {
      await page.click('.cal-toggle');
      await page.click('#cal-tab-ph');
      await page.waitForTimeout(400);
    },
  },
  { name: '12-sign-in-error', scene: 'login',
    act: async (page) => {
      await page.fill('input[type=email]', 'team@aquanode.local');
      await page.fill('input[type=password]', 'wrong-password');
      await page.click('button.primary');
      await page.waitForSelector('.form-error');
    },
  },
];

// ---------- status + navigation bars ----------
adb('shell', 'settings', 'put', 'global', 'sysui_demo_allowed', '1');
demo('enter');
// The device's own time, so the status bar agrees with the times in the app.
demo('clock', ['-e', 'hhmm', adb('shell', 'date', '+%H%M').toString().trim()]);
demo('battery', ['-e', 'level', '100', '-e', 'plugged', 'false']);
demo('network', ['-e', 'wifi', 'show', '-e', 'level', '4', '-e', 'fully', 'true']);
demo('network', ['-e', 'mobile', 'hide']);
demo('notifications', ['-e', 'visible', 'false']);

const browser = await chromium.connectOverCDP('http://localhost:9222');
const ctx = browser.contexts()[0];
const page = await ctx.newPage();
const cdp = await ctx.newCDPSession(page);

// Bars: screenshot the device with the app open, so Chrome tints the status bar with the app's theme colour.
await page.goto(BASE + '?scene=good');
await page.waitForTimeout(2500);
writeFileSync(new URL('_device.png', OUT), adb('exec-out', 'screencap', '-p'));

await cdp.send('Emulation.setDeviceMetricsOverride', { width: CSS_W, height: CSS_H, deviceScaleFactor: DPR, mobile: true });
await cdp.send('Emulation.setScrollbarsHidden', { hidden: true }).catch(() => {});

// align 'top' (default): the element's top just under the screen top. 'bottom': its bottom just above the screen bottom.
const scrollTo = (page, f) => page.evaluate(({ sel, off, align }) => {
  const r = document.querySelector(sel).getBoundingClientRect();
  window.scrollTo(0, align === 'bottom' ? r.bottom + window.scrollY - window.innerHeight + off : r.top + window.scrollY - off);
}, { sel: f.scroll, off: f.offset ?? 16, align: f.align ?? 'top' });

for (const f of FRAMES) {
  await page.goto(`${BASE}?scene=${f.scene}`);
  await page.waitForLoadState('networkidle').catch(() => {});
  await page.waitForTimeout(1800);                       // fonts, first readings, count-up tween
  if (f.scroll) {
    await scrollTo(page, f);
  }
  if (f.act) await f.act(page);
  if (f.scroll && f.act) {                               // the panel may have grown: line it up again
    await scrollTo(page, f);
  }
  await page.waitForTimeout(f.wait ?? 900);
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  writeFileSync(new URL(`${f.name}.png`, OUT), Buffer.from(data, 'base64'));
  console.log('captured', f.name);
}

await cdp.send('Emulation.clearDeviceMetricsOverride');
await page.close();
demo('exit');
console.log(JSON.stringify({ CSS_W, CSS_H, DPR, ...SCREEN }));
process.exit(0);
