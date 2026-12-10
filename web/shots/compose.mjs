// Puts each raw emulator capture in a phone frame and builds the report figure.
//   node shots/compose.mjs      (after capture-android.mjs)
// Out: shots/out/phones/<name>.png   one framed phone each (transparent background)
//      shots/out/figure.png          the selected frames in a 2 x 5 grid, like the report template
//      shots/out/contact-sheet.png   every frame with its name, to pick from
// Rendering uses the Microsoft Edge that ships with Windows (no browser download needed).
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const RAW = new URL('./out/raw/', import.meta.url);
const OUT = new URL('./out/', import.meta.url);
mkdirSync(new URL('phones/', OUT), { recursive: true });

const SCREEN = { w: 1080, h: 2400, status: 132, nav: 63 };
const FIGURE = [
  '01-sign-in', '02-home-healthy', '03-controls-pump-running', '08-water-over-time', '09-activity',
  '06-needs-attention', '05-feeding-skipped', '04-feeding', '10-settings', '11-calibration',
];

const uri = (file) => 'data:image/png;base64,' + readFileSync(new URL(file, RAW)).toString('base64');
const device = uri('_device.png');
const names = readdirSync(RAW).filter((f) => /^\d\d-.*\.png$/.test(f)).map((f) => f.slice(0, -4)).sort();

// One phone. Screen is drawn at 1/3 scale (360 x 800 CSS px); pages render at 3x, so pixels stay 1:1.
const phone = (name) => `
  <div class="phone">
    <div class="screen">
      <div class="bar" style="height:${SCREEN.status / 3}px;background-image:url(${device});background-position:top"></div>
      <img class="app" src="${uri(name + '.png')}">
      <div class="bar" style="height:${SCREEN.nav / 3}px;background-image:url(${device});background-position:bottom"></div>
      <i class="cam"></i>
    </div>
    <i class="btn power"></i><i class="btn vol"></i>
  </div>`;

const css = `
  * { box-sizing: border-box; margin: 0; }
  body { background: transparent; font-family: 'Segoe UI', Arial, sans-serif; }
  .phone { position: relative; width: 384px; height: 824px; padding: 12px; border-radius: 52px;
    background: linear-gradient(145deg, #3a3d42, #16181b 40%, #2a2d31);
    box-shadow: inset 0 0 0 1.5px #55595f, inset 0 0 0 4px #0b0c0e, 0 18px 40px rgba(0,0,0,.28), 0 4px 10px rgba(0,0,0,.2); }
  .screen { position: relative; width: 360px; height: 800px; border-radius: 40px; overflow: hidden; background: #000;
    display: flex; flex-direction: column; }
  .bar { width: 360px; flex: none; background-size: 360px 800px; background-repeat: no-repeat; }
  .app { width: 360px; height: ${(SCREEN.h - SCREEN.status - SCREEN.nav) / 3}px; flex: none; display: block; }
  .cam { position: absolute; top: 13px; left: 50%; width: 17px; height: 17px; margin-left: -8.5px; border-radius: 50%;
    background: radial-gradient(circle at 40% 40%, #2b3340 0 25%, #050608 45%); box-shadow: 0 0 0 1.5px #101114; }
  .btn { position: absolute; right: -3px; width: 4px; border-radius: 0 3px 3px 0; background: #2a2d31; }
  .power { top: 170px; height: 64px; } .vol { top: 260px; height: 110px; }
  .grid { display: grid; grid-template-columns: repeat(5, 384px); gap: 44px 40px; padding: 40px; background: #fff; width: max-content; }
  .sheet { display: grid; grid-template-columns: repeat(6, 384px); gap: 28px 32px; padding: 32px; background: #f3f4f2; width: max-content; }
  .sheet figcaption { font: 600 20px/1.4 'Segoe UI', sans-serif; color: #222; text-align: center; margin-top: 10px; }
`;
const html = (body) => `<!doctype html><html><head><style>${css}</style></head><body>${body}</body></html>`;

const browser = await chromium.launch({ channel: 'msedge' });
const page = await browser.newPage({ deviceScaleFactor: 3, viewport: { width: 2400, height: 1000 } });

for (const n of names) {
  await page.setContent(html(phone(n)));
  await page.locator('.phone').screenshot({ path: new URL(`phones/${n}.png`, OUT).pathname.slice(1), omitBackground: true });
}

await page.setContent(html(`<div class="grid">${FIGURE.map(phone).join('')}</div>`));
await page.locator('.grid').screenshot({ path: new URL('figure.png', OUT).pathname.slice(1) });

await page.setViewportSize({ width: 2600, height: 1000 });
await page.setContent(html(`<div class="sheet">${names.map((n) => `<figure>${phone(n)}<figcaption>${n}</figcaption></figure>`).join('')}</div>`));
await page.locator('.sheet').screenshot({ path: new URL('contact-sheet.png', OUT).pathname.slice(1), scale: 'css' });

await browser.close();
console.log('phones:', names.length, '| figure:', FIGURE.length, 'frames');
