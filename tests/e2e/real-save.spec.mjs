// End-to-end: the real desktop app (Electron + bundled Python + engine) editing a real decrypted save.
// Never runs in CI: it needs a save of your own. Point it at one (it works on a temporary copy):
//   SAVE_LAB_REAL_SAVE=/path/to/story.jsav npm run test:e2e
//   SAVE_LAB_APP=/path/to/packaged/executable   (optional: test a packaged build instead of `electron .`)
//   SAVE_LAB_E2E_SHOTS=/some/folder             (optional: a screenshot per tab)
import { copyFileSync, mkdtempSync, rmSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { _electron as electron } from 'playwright';
import { test, expect } from 'playwright/test';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const REAL_SAVE = process.env.SAVE_LAB_REAL_SAVE;
const APP = process.env.SAVE_LAB_APP;
const SHOTS = process.env.SAVE_LAB_E2E_SHOTS;
const TABS = ['Overview', 'Money', 'Characters', 'Outfits', 'Completion', 'Cheats', 'Stats', 'About'];

test.skip(!REAL_SAVE, 'Set SAVE_LAB_REAL_SAVE to a decrypted story save to run the end-to-end test.');

let work;
let app;
let page;
const problems = [];

test.beforeAll(async () => {
  work = mkdtempSync(path.join(os.tmpdir(), 'save-lab-e2e-'));
  copyFileSync(REAL_SAVE, path.join(work, 'story.jsav'));
  app = APP ? await electron.launch({ executablePath: APP, args: [] })
    : await electron.launch({ args: [ROOT], cwd: ROOT });
  page = await app.firstWindow();
  page.on('console', message => { if (message.type() === 'error') problems.push(message.text()); });
  page.on('pageerror', error => problems.push(String(error)));
});

test.afterAll(async () => {
  await app?.close();
  if (work) rmSync(work, { recursive: true, force: true });
});

const stubDialogs = (open, save) => app.evaluate(({ dialog }, paths) => {
  dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [paths.open] });
  dialog.showSaveDialog = async () => ({ canceled: false, filePath: paths.save });
}, { open, save });

const cssId = value => String(value).replace(/[^A-Za-z0-9_-]/g, '_');
const luciaOutfits = report => (report.outfits?.characters || []).find(character => character.key === 'lucia');

// The after-save panel through the real shell: Show in folder reaches showItemInFolder with the saved file only, and a
// link reaches openExternal only when it is on the allowlist. Both are stubbed, so no window opens.
async function checkAfterSavePanel(output) {
  await app.evaluate(({ shell }) => {
    globalThis.saveLabShown = [];
    globalThis.saveLabOpened = [];
    shell.showItemInFolder = (file) => { globalThis.saveLabShown.push(file); };
    shell.openExternal = async (url) => { globalThis.saveLabOpened.push(url); };
  });
  const panel = page.getByRole('region', { name: 'What to do next' });
  await panel.getByRole('button', { name: 'Show in folder' }).click();
  await expect.poll(() => app.evaluate(() => globalThis.saveLabShown)).toEqual([output]);
  const refused = await page.evaluate(() => window.saveLab.showInFolder('/elsewhere.jsav').then(() => null,
    error => error.data.key));
  expect(refused).toBe('show_in_folder_refused');
  const next = panel.getByRole('link', { name: 'Next: put it back on your PS5 with GarlicTransfer' });
  const href = await next.getAttribute('href');
  // The refused look-alike goes first, so by the time the allowed link is recorded the refusal has been handled.
  await page.evaluate(() => { window.open('https://github.com.evil.example/htsecurity/GTA-VI-Save-Lab'); });
  await next.click();
  await expect.poll(() => app.evaluate(() => globalThis.saveLabOpened)).toEqual([href]);
  expect(app.windows()).toHaveLength(1);
}

async function shoot(name) {
  if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: true });
}

test('open, edit money, outfits, completion and cheats, save, and read the copy back', async () => {
  const input = path.join(work, 'story.jsav');
  const output = path.join(work, 'story-edited.jsav');
  await stubDialogs(input, output);
  // The UI starts in the system language (or the last one picked); the test reads English.
  await page.getByRole('combobox').first().selectOption('en');

  await page.getByRole('button', { name: 'Open save' }).click();
  await expect(page.getByRole('tab', { name: 'Overview' })).toBeVisible({ timeout: 30_000 });
  const before = await page.evaluate(() => window.saveLab.call('inspect', {}));

  for (const tab of TABS) {
    await page.getByRole('tab', { name: tab }).click();
    await shoot(`tab-${tab.toLowerCase()}`);
  }

  await page.getByRole('tab', { name: 'Money' }).click();
  await page.getByRole('button', { name: 'All to max' }).click();
  // One outfit for Lucía, when she has room and an outfit Save Lab offers to add (ui/app.js names its checkbox).
  const lucia = luciaOutfits(before);
  const added = lucia?.room?.free > 0 ? lucia.outfits.find(outfit => outfit.state === 'add') : null;
  if (added) {
    await page.getByRole('tab', { name: 'Outfits' }).click();
    await page.locator(`#outfit-add-lucia-${cssId(added.id)}`).check();
  }
  await page.getByRole('tab', { name: 'Completion' }).click();
  await page.getByRole('button', { name: 'Select tested parts' }).click();
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await shoot('planned');

  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('status')).toContainText('Saved', { timeout: 60_000 });
  await shoot('saved');
  await checkAfterSavePanel(output);

  const after = await page.evaluate(async file => {
    await window.saveLab.call('open', { path: file });
    return window.saveLab.call('inspect', {});
  }, output);

  expect(after.cheats.unlocked).toBe(after.cheats.known);
  // A save whose tested parts were already done keeps its figure: it must not drop, and every tested part must read
  // complete, i.e. applying them again to the copy changes no byte (the save's sha256 stays the opened file's).
  expect(after.completion.now).toBeGreaterThanOrEqual(before.completion.now);
  const tested = after.completion.parts.filter(part => part.available && part.risk === 'tested').map(part => part.key);
  if (tested.length) {
    const opened = await page.evaluate(file => window.saveLab.call('open', { path: file }), output);
    const again = await page.evaluate(([plan, file]) => window.saveLab.call('save', { plan, output: file }),
      [{ completion: { parts: tested } }, path.join(work, 'story-again.jsav')]);
    expect(again.sha256).toBe(opened.sha256);
  }
  for (const item of after.money.items) expect(item.value).toBe(item.max);
  if (added) {
    const now = luciaOutfits(after).outfits.find(outfit => outfit.id === added.id);
    expect(now.state).toBe('has');
  } else {
    test.info().annotations.push({ type: 'outfits', description: 'Lucía has no room or no outfit to add: step skipped' });
  }
  expect(problems).toEqual([]);
});

test('Spanish labels and a friendly error for a file that is not a save', async () => {
  const notASave = path.join(work, 'notes.jsav');
  copyFileSync(path.join(ROOT, 'LICENSE'), notASave);
  await stubDialogs(notASave, path.join(work, 'unused.jsav'));
  await page.getByLabel('Language').selectOption('es');
  await page.getByRole('button', { name: 'Abrir otra' }).click();
  await expect(page.getByRole('alert')).toContainText('JSAV');
  await shoot('error-es');
  expect(problems).toEqual([]);
});
