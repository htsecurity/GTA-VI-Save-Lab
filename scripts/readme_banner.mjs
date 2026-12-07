#!/usr/bin/env node
// The README banners (docs/images/banner-en.png and banner-es.png, 1280x640), rendered with Playwright.
//   node scripts/readme_banner.mjs [output folder]   (default: docs/images)
// The framed screenshot is a real capture of the editor page against the fake bridge (made-up data, never a real save):
// the Outfits tab in the light theme, with two tested outfits ticked into Lucia's empty slots, so the Tested badges
// show. The Spanish banner captures the page in Spanish. Fonts are the system's (SF Pro on macOS), as in the app.
// Exits non-zero if a tested badge is missing, if any banner text is clipped or overlaps, if the screenshot stops short
// of the right edge, or if a PNG is empty or over the size limit (nothing is written then).
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from 'playwright';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.resolve(process.argv[2] || path.join(ROOT, 'docs', 'images'));
const PAGE_URL = `${pathToFileURL(path.join(ROOT, 'ui', 'index.html')).href}?bridge=fake`;
const LOGO = readFileSync(path.join(ROOT, 'ui', 'assets', 'logo.svg'));
const BANNER = { width: 1280, height: 640 };
const MAX_BYTES = 400 * 1024;
// Tall enough that the sticky save bar sits below the captured area.
const APP_VIEWPORT = { width: 1280, height: 1300 };
const APP_SCALE = 2;
// The part of the editor page shown in the frame (CSS pixels, from the top left), and how it is scaled down.
const CAPTURE = { x: 0, y: 0, width: 980, height: 680 };
const FRAME_SCALE = 0.62;
// The frame starts here and runs off the banner's right edge, like the old banner's.
const FRAME_LEFT = 676;
const FRAME_TOP = 56;
// Both go into Lucia's truly empty slots (5 and 8) on the fake bridge, so both adds are Tested. They sit next to each
// other near the top of her list, so both Tested badges fit in the frame in both languages.
const OUTFITS = [{ name: 'Dock Worker (hood up)', id: 'l-dock-up' }, { name: 'Dock Worker (hood down)', id: 'l-dock-down' }];

const ATTRIBUTION = 'Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)';
const COPY = {
  en: {
    file: 'banner-en.png', locale: 'en-US', open: 'Open save', tab: 'Outfits', tested: 'Tested',
    tagline: ['Free save editor for', 'GTA VI story saves'],
    checks: ['works on a copy', 'saved outfits for Lucía and Jason (new in 1.1)', 'no jailbreak needed (with GarlicTransfer)'],
    pills: ['macOS (Apple Silicon) · Windows, Linux and Intel Mac in beta', 'Story mode only'],
    caption: 'Made-up demo save',
    credits: [
      ATTRIBUTION,
      'Modified version of Save Garage, not the official one, and not endorsed by NotHGM.',
      'Not affiliated with Sony, Rockstar, GarlicTransfer, GarlicSaves or Save Garage · GPL-3.0',
      'Money editor: CoreyLyu76 · Cheat list: EizoVoid · GarlicTransfer by earthonion · GarlicSaves volunteers',
    ],
  },
  es: {
    file: 'banner-es.png', locale: 'es-ES', open: 'Abrir partida', tab: 'Conjuntos', tested: 'Probado',
    tagline: ['Editor gratuito de partidas', 'de historia de GTA VI'],
    checks: ['trabaja sobre una copia', 'conjuntos guardados de Lucía y Jason (novedad de la 1.1)',
      'sin jailbreak (con GarlicTransfer)'],
    pills: ['macOS (Apple Silicon) · Windows, Linux y Mac Intel en beta', 'Solo modo historia'],
    caption: 'Partida de demostración inventada',
    credits: [
      ATTRIBUTION,
      'Versión modificada de Save Garage, no la oficial, y NotHGM no la respalda.',
      'Sin relación con Sony, Rockstar, GarlicTransfer, GarlicSaves ni Save Garage · GPL-3.0',
      'Editor de dinero: CoreyLyu76 · Lista de trucos: EizoVoid · GarlicTransfer, de earthonion · Voluntarios de GarlicSaves',
    ],
  },
};

const escapeHtml = text => text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const dataUrl = (type, bytes) => `data:${type};base64,${Buffer.from(bytes).toString('base64')}`;

/** The Outfits tab with the tested adds ticked, cropped to CAPTURE. */
async function captureApp(browser, copy) {
  const context = await browser.newContext({
    viewport: APP_VIEWPORT, deviceScaleFactor: APP_SCALE, locale: copy.locale, colorScheme: 'light',
  });
  try {
    const page = await context.newPage();
    await page.goto(PAGE_URL);
    await page.getByRole('button', { name: copy.open }).click();
    await page.getByRole('tab', { name: copy.tab }).click();
    await page.getByRole('tabpanel').waitFor();
    for (const outfit of OUTFITS) {
      await page.getByRole('checkbox', { name: outfit.name }).check();
      const badge = (await page.getByTestId(`risk-outfit-${outfit.id}`).textContent()).trim();
      if (badge !== copy.tested) throw new Error(`${copy.file}: ${outfit.name} shows "${badge}", not "${copy.tested}"`);
    }
    await page.waitForLoadState('networkidle');
    await page.mouse.move(0, 0); // no hover state on the last checkbox
    return await page.screenshot({ clip: CAPTURE });
  } finally {
    await context.close();
  }
}

function bannerHtml(copy, shot) {
  const image = { width: Math.round(CAPTURE.width * FRAME_SCALE), height: Math.round(CAPTURE.height * FRAME_SCALE) };
  const frame = { width: BANNER.width - FRAME_LEFT, height: image.height };
  const lines = items => items.map(item => `<li>${escapeHtml(item)}</li>`).join('');
  return `<!doctype html><html lang="${copy.locale}"><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: ${BANNER.width}px; height: ${BANNER.height}px; overflow: hidden; }
  body {
    position: relative; color: #e8edf3; -webkit-font-smoothing: antialiased;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
    background: radial-gradient(ellipse 70% 80% at 18% 22%, #172431 0%, rgba(23, 36, 49, 0) 70%), #0e141b;
  }
  body::before {
    content: ""; position: absolute; inset: 0;
    background-image: linear-gradient(rgba(255, 255, 255, 0.035) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255, 255, 255, 0.035) 1px, transparent 1px);
    background-size: 32px 32px;
    -webkit-mask-image: radial-gradient(ellipse 60% 70% at 15% 10%, #000 0%, transparent 75%);
  }
  .left { position: absolute; left: 60px; top: 62px; width: 600px; }
  .brand { display: flex; align-items: center; gap: 22px; }
  .brand img { width: 76px; height: 76px; display: block; }
  h1 { font-size: 54px; font-weight: 700; letter-spacing: -0.5px; line-height: 1; white-space: nowrap; }
  .tagline { margin-top: 30px; font-size: 32px; font-weight: 700; line-height: 1.22; letter-spacing: -0.2px; }
  .tagline span { display: block; white-space: nowrap; }
  ul { list-style: none; margin-top: 20px; }
  li { position: relative; padding-left: 40px; font-size: 22px; line-height: 1.6; white-space: nowrap; }
  li::before {
    content: ""; position: absolute; left: 4px; top: 9px; width: 9px; height: 15px;
    border: solid #3cc3cf; border-width: 0 3px 3px 0; transform: rotate(45deg);
  }
  .pills { margin-top: 18px; display: flex; flex-direction: column; align-items: flex-start; gap: 10px; }
  .pill {
    font-size: 18px; font-weight: 500; color: #c9d2dc; white-space: nowrap;
    padding: 7px 15px; border-radius: 999px; background: #1a222c; border: 1px solid #2c3743;
  }
  .frame {
    position: absolute; left: ${FRAME_LEFT}px; top: ${FRAME_TOP}px; width: ${frame.width}px; height: ${frame.height}px; overflow: hidden;
    border-radius: 10px 0 0 10px; border: 1px solid #2f3b48; border-right: 0;
    box-shadow: 0 18px 48px rgba(0, 0, 0, 0.55);
  }
  .frame img { display: block; width: ${image.width}px; height: ${image.height}px; }
  .caption { position: absolute; left: ${FRAME_LEFT}px; top: ${FRAME_TOP + frame.height + 12}px; font-size: 16px; color: #9aa6b2; }
  .credits { position: absolute; left: 60px; bottom: 20px; font-size: 16px; line-height: 25px; color: #8e9aa6; }
  .credits p { white-space: nowrap; }
</style></head><body>
  <div class="left" data-check>
    <div class="brand"><img src="${dataUrl('image/svg+xml', LOGO)}" alt=""><h1>GTA VI Save Lab</h1></div>
    <p class="tagline">${copy.tagline.map(line => `<span>${escapeHtml(line)}</span>`).join('')}</p>
    <ul>${lines(copy.checks)}</ul>
    <div class="pills">${copy.pills.map(pill => `<span class="pill">${escapeHtml(pill)}</span>`).join('')}</div>
  </div>
  <div class="frame"><img src="${dataUrl('image/png', shot)}" alt=""></div>
  <p class="caption">${escapeHtml(copy.caption)}</p>
  <div class="credits">${copy.credits.map(line => `<p>${escapeHtml(line)}</p>`).join('')}</div>
</body></html>`;
}

/** Problems with the layout: text running into the frame or off the banner, the left column over the credits, or a
 * screenshot that stops short of the right edge. */
async function layoutProblems(page) {
  return page.evaluate(({ width, height }) => {
    const problems = [];
    const box = selector => document.querySelector(selector).getBoundingClientRect();
    // The text's own extent, which nowrap lets run past its box.
    const textBox = node => {
      const range = document.createRange();
      range.selectNodeContents(node);
      return range.getBoundingClientRect();
    };
    const frameLeft = box('.frame').left;
    if (box('.frame').right < width || box('.frame img').right < width) {
      problems.push('the screenshot stops short of the right edge');
    }
    const credits = box('.credits');
    for (const node of document.querySelectorAll('.left h1, .tagline span, .left li, .pill')) {
      const right = Math.max(node.getBoundingClientRect().right * (node.classList.contains('pill') ? 1 : 0),
        textBox(node).right);
      if (right > frameLeft - 12) problems.push(`"${node.textContent}" runs into the screenshot (${Math.round(right)}px)`);
    }
    if (box('.left').bottom > credits.top - 12) problems.push('the left column runs into the credits');
    if (box('.caption').bottom > credits.top - 8) problems.push('the caption runs into the credits');
    for (const node of document.querySelectorAll('.credits p, .caption')) {
      const rect = textBox(node);
      if (rect.right > width - 20 || rect.bottom > height) problems.push(`"${node.textContent}" runs off the banner`);
    }
    return problems;
  }, BANNER);
}

async function renderBanner(browser, copy, shot) {
  const context = await browser.newContext({ viewport: BANNER, deviceScaleFactor: 1, colorScheme: 'dark' });
  try {
    const page = await context.newPage();
    await page.setContent(bannerHtml(copy, shot), { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    const problems = await layoutProblems(page);
    if (problems.length) throw new Error(`${copy.file}: ${problems.join('; ')}`);
    return await page.screenshot();
  } finally {
    await context.close();
  }
}

// Checked before writing, so a failed banner never leaves an oversize or empty PNG behind.
function check(name, image) {
  if (image.length === 0 || image.length > MAX_BYTES) {
    throw new Error(`${name} is ${image.length} bytes (limit ${MAX_BYTES})`);
  }
  return image.length;
}

async function main() {
  mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  try {
    for (const copy of Object.values(COPY)) {
      const shot = await captureApp(browser, copy);
      const image = await renderBanner(browser, copy, shot);
      const bytes = check(copy.file, image);
      const file = path.join(OUT, copy.file);
      writeFileSync(file, image);
      console.log(`${file}  ${Math.round(bytes / 1024)} KB`);
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error.message);
  process.exit(1);
});
