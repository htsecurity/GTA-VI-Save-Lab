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
const TABS = ['Overview', 'Money', 'Characters', 'Completion', 'Cheats', 'Stats', 'About'];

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

async function shoot(name) {
  if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: true });
}

test('open, edit money, completion and cheats, save, and read the copy back', async () => {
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
  await page.getByRole('tab', { name: 'Completion' }).click();
  await page.getByRole('button', { name: 'Select tested parts' }).click();
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock all cheats' }).click();
  await shoot('planned');

  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('status')).toContainText('Saved', { timeout: 60_000 });
  await shoot('saved');

  const after = await page.evaluate(async file => {
    await window.saveLab.call('open', { path: file });
    return window.saveLab.call('inspect', {});
  }, output);

  expect(after.cheats.unlocked).toBe(after.cheats.known);
  expect(after.completion.now).toBeGreaterThan(before.completion.now);
  for (const item of after.money.items) expect(item.value).toBe(item.max);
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
