#!/usr/bin/env node
// Screenshots for the README, taken from the editor page against the fake bridge (made-up data, never a real save).
//   node scripts/readme_screenshots.mjs [output folder]   (default: docs/screenshots)
// Each shot uses a fresh browser context, so the language the page remembers never leaks between shots.
// Exits non-zero if a screenshot is empty or over the size limit (nothing is written then), or if the Completion
// shot has no After figure. SAVELAB_FAKE_BRIDGE_OPTIONS (JSON) tunes the fake bridge, e.g. '{"previewDelayFirstOpen":1500}'
// to check that a slow preview is waited for.
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from 'playwright';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.resolve(process.argv[2] || path.join(ROOT, 'docs', 'screenshots'));
const PAGE_URL = `${pathToFileURL(path.join(ROOT, 'ui', 'index.html')).href}?bridge=fake`;
const VIEWPORT = { width: 1280, height: 800 };
// Tall enough that the whole Outfits panel, with all ten of Lucía's saved-outfit slots, sits above the sticky save
// bar in both languages (Spanish has an extra note and longer hints, so it needs the most room).
const OUTFITS_VIEWPORT = { width: 1280, height: 1300 };
const SCALE = 2;
const MAX_BYTES = 400 * 1024;
// The two tall Outfits shots carry more detail than the 1280x800 ones, so they get a higher cap.
const OUTFITS_MAX_BYTES = 512 * 1024;
const PREVIEW_TIMEOUT_MS = 10_000;
const NO_FIGURE = '—';
const BRIDGE_OPTIONS = JSON.parse(process.env.SAVELAB_FAKE_BRIDGE_OPTIONS || '{}');

// The After figure is worked out by a preview call; wait for it rather than relying on the fake bridge's timing.
async function selectTestedParts(page) {
  await page.getByRole('button', { name: 'Select tested parts' }).click();
  await page.waitForFunction(empty => {
    const node = document.querySelector('[data-testid="completion-after"]');
    return Boolean(node) && node.textContent.trim() !== empty;
  }, NO_FIGURE, { timeout: PREVIEW_TIMEOUT_MS }).catch(error => {
    throw new Error(`completion.png: the After figure never loaded (${error.message.split('\n')[0]})`);
  });
  await assertAfterFigure(page);
}

async function assertAfterFigure(page) {
  const text = (await page.getByTestId('completion-after').textContent()).trim();
  if (text === NO_FIGURE) throw new Error(`completion.png: the After figure is still "${NO_FIGURE}"`);
}

// One tested outfit ticked, so the shot shows where the add goes and the change count.
async function tickOneOutfit(page) {
  await page.getByRole('checkbox', { name: 'Beach Day' }).check();
}

const SHOTS = [
  { file: 'overview.png', tab: 'Overview' },
  { file: 'money.png', tab: 'Money' },
  { file: 'completion.png', tab: 'Completion', prepare: selectTestedParts },
  { file: 'cheats.png', tab: 'Cheats' },
  // Taller, so the first two edits' hints (the profile one wraps) aren't cut off behind the sticky save bar.
  { file: 'characters.png', tab: 'Characters', viewport: { width: 1280, height: 920 } },
  { file: 'outfits.png', tab: 'Outfits', viewport: OUTFITS_VIEWPORT, maxBytes: OUTFITS_MAX_BYTES, prepare: tickOneOutfit },
  { file: 'overview-dark.png', tab: 'Overview', colorScheme: 'dark' },
  { file: 'es-money.png', tab: 'Dinero', locale: 'es-ES', open: 'Abrir partida' },
  { file: 'es-outfits.png', tab: 'Conjuntos', locale: 'es-ES', open: 'Abrir partida', viewport: OUTFITS_VIEWPORT,
    maxBytes: OUTFITS_MAX_BYTES, prepare: tickOneOutfit },
];

async function take(browser, shot) {
  const context = await browser.newContext({
    viewport: shot.viewport || VIEWPORT, deviceScaleFactor: SCALE,
    locale: shot.locale || 'en-US', colorScheme: shot.colorScheme || 'light',
  });
  try {
    await context.addInitScript(options => { window.__fakeBridgeOptions = options; }, BRIDGE_OPTIONS);
    const page = await context.newPage();
    await page.goto(PAGE_URL);
    await page.getByRole('button', { name: shot.open || 'Open save' }).click();
    await page.getByRole('tab', { name: shot.tab }).click();
    await page.getByRole('tabpanel').waitFor();
    if (shot.prepare) await shot.prepare(page);
    await page.waitForLoadState('networkidle');
    await page.mouse.move(0, 0); // no hover or pressed state on the last button clicked
    return await page.screenshot();
  } finally {
    await context.close();
  }
}

// Checked before writing, so a failed shot never leaves an oversize or empty PNG behind.
function check(name, image, maxBytes = MAX_BYTES) {
  if (image.length === 0 || image.length > maxBytes) throw new Error(`${name} is ${image.length} bytes (limit ${maxBytes})`);
  return image.length;
}

async function main() {
  mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  try {
    for (const shot of SHOTS) {
      const image = await take(browser, shot);
      const bytes = check(shot.file, image, shot.maxBytes);
      const file = path.join(OUT, shot.file);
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
