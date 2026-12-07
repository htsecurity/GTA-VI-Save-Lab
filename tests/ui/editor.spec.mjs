// The editor page, loaded from disk the way the desktop app loads it, driven against tests/ui/fake-bridge.js.
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { test, expect } from 'playwright/test';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const fileUrl = relative => pathToFileURL(path.join(ROOT, relative)).href;
const CREDIT = 'Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)';

async function start(page, options = {}) {
  await page.addInitScript(value => { window.__fakeBridgeOptions = value; }, options);
  await page.goto(fileUrl('ui/index.html') + '?bridge=fake');
}

async function openSave(page, options = {}) {
  await start(page, options);
  await page.getByRole('button', { name: 'Open save' }).click();
  await expect(page.getByRole('tab', { name: 'Overview' })).toBeVisible();
}

const lastSave = page => page.evaluate(() => window.__fakeBridge.lastSave);

test('unlock all cheats and save a copy', async ({ page }) => {
  await page.goto(fileUrl('ui/index.html') + '?bridge=fake');
  await page.getByRole('button', { name: 'Open save' }).click();
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await expect(page.getByText('Experimental')).toBeVisible();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect(await page.evaluate(() => window.__fakeBridge.lastSave.plan)).toEqual({ cheats: 'all' });
  await expect(page.getByRole('status')).toContainText('Saved');
});

test('switches to Spanish', async ({ page }) => {
  await openSave(page);
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByRole('tab', { name: 'Trucos' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Guardar copia editada' })).toBeVisible();
  expect(await page.evaluate(() => window.__fakeBridge.language)).toBe('es');
});

test('non-JSAV file shows the friendly error', async ({ page }) => {
  await start(page, { openError: 'jsav_required' });
  await page.getByRole('button', { name: 'Open save' }).click();
  await expect(page.getByRole('alert')).toContainText("This isn't a decrypted GTA VI story save");
  await expect(page.getByRole('tab')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Save edited copy' })).toHaveCount(0);
});

test('a bad second file leaves nothing of the first one to edit', async ({ page }) => {
  await openSave(page, { secondOpenError: 'jsav_required' });
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Open another' }).click();
  await expect(page.getByRole('alert')).toContainText("This isn't a decrypted GTA VI story save");
  await expect(page.getByRole('tab')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Save edited copy' })).toHaveCount(0);
});

test.describe('system language', () => {
  test.describe('Spanish system', () => {
    test.use({ locale: 'es-ES' });
    test('opens in Spanish', async ({ page }) => {
      await start(page);
      await expect(page.getByRole('button', { name: 'Abrir partida' })).toBeVisible();
    });
  });
  test.describe('French system', () => {
    test.use({ locale: 'fr-FR' });
    test('falls back to English', async ({ page }) => {
      await start(page);
      await expect(page.getByRole('button', { name: 'Open save' })).toBeVisible();
    });
  });
});

test('a save without stored balances explains why and other edits still save', async ({ page }) => {
  await openSave(page, { money: { items: [], note: 'zero_not_stored' } });
  await page.getByRole('tab', { name: 'Money' }).click();
  await expect(page.getByText('No balances to edit')).toBeVisible();
  await expect(page.getByRole('table')).toHaveCount(0);
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ cheats: 'all' });
});

test('a section the engine cannot read is unavailable on its own', async ({ page }) => {
  await openSave(page, { unavailable: ['stats'], unavailableParts: ['hoops'] });
  await page.getByRole('tab', { name: 'Stats' }).click();
  await expect(page.getByRole('tabpanel')).toContainText('Not available for this save');
  await page.getByRole('tab', { name: 'Completion' }).click();
  await expect(page.getByRole('checkbox', { name: /hoops/i })).toBeDisabled();
  await expect(page.getByRole('checkbox', { name: /gyms/i })).toBeEnabled();
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ cheats: 'all' });
});

test('an existing output file is refused and nothing is written', async ({ page }) => {
  await openSave(page, { saveError: 'output_exists' });
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('status')).toContainText('already exists');
  expect(await lastSave(page)).toBeNull();
});

test('choosing the input file as the output is refused before saving', async ({ page }) => {
  const source = '/Users/tester/GTA VI/story.jsav';
  await openSave(page, { path: source, chooseOutput: source });
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('status')).toContainText('never overwrites');
  expect(await page.evaluate(() => window.__fakeBridge.saveAttempts)).toBe(0);
});

test('paths with spaces, accents and a drive letter stay unchanged', async ({ page }) => {
  const source = 'C:\\Users\\Ñu ño\\Partidas GTA\\story save 1';
  await openSave(page, { path: source });
  expect(await page.evaluate(() => window.__fakeBridge.lastOpen.path)).toBe(source);
  await expect(page.getByTestId('source-path')).toHaveText(source);
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect(await page.evaluate(() => window.__fakeBridge.lastSuggested)).toBe(`${source}-edited`);
  expect((await lastSave(page)).output).toBe(`${source}-edited`);
  await expect(page.getByRole('status')).toContainText(`${source}-edited`);
});

test('the suggested output keeps the extension last', async ({ page }) => {
  await openSave(page, { path: '/Users/tester/GTA.VI saves/story.jsav' });
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect(await page.evaluate(() => window.__fakeBridge.lastSuggested)).toBe('/Users/tester/GTA.VI saves/story-edited.jsav');
});

test('money: to max, limits, warnings and the stacks switch', async ({ page }) => {
  const items = [
    { id: '0:912:bank', kind: 'bank', owner: 'family', value: 300000, max: 223844, maxStacks: 8723844, min: 1000 },
    { id: '0:921:savings', kind: 'savings', owner: 'family', value: 2500000, max: 2000000, maxStacks: null, min: 0 },
    { id: '0:970:cash', kind: 'cash', owner: 'jason', value: 300, max: 20000, maxStacks: null, min: 0 },
  ];
  await openSave(page, { money: { items, note: null } });
  await page.getByRole('tab', { name: 'Money' }).click();
  await expect(page.getByText("Balances of 0 aren't stored in the save")).toBeVisible();
  const stacks = page.getByRole('switch', { name: /extra stacks/i });
  await expect(stacks).not.toBeChecked();
  await expect(page.getByText(
    "Save Garage can store more than your BuckMe tier's limit in the bank by adding money stacks. Off by default.",
  )).toBeVisible();
  await page.getByRole('button', { name: 'To max: Family, Bank' }).click();
  await expect(page.getByText(
    "This balance holds 300,000, above your BuckMe tier's limit (223,844). To max would lower it to 223,844.",
  )).toBeVisible();
  // Savings and cash have the game's limit, not a BuckMe tier's.
  await page.getByRole('button', { name: 'To max: Family, Savings' }).click();
  await expect(page.getByText(
    "This balance holds 2,500,000, above the game's limit (2,000,000). To max would lower it to 2,000,000.",
  )).toBeVisible();
  await expect(page.getByText('lets you spend')).toHaveCount(0);
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByText(
    'Este saldo tiene 300.000, por encima del límite de tu nivel de BuckMe (223.844). Al máximo lo bajaría a 223.844.',
  )).toBeVisible();
  await expect(page.getByText(
    'Este saldo tiene 2.500.000, por encima del límite del juego (2.000.000). Al máximo lo bajaría a 2.000.000.',
  )).toBeVisible();
  await expect(page.getByText(
    'Save Garage puede guardar en el banco más del límite de tu nivel de BuckMe añadiendo montones de dinero. '
    + 'Desactivado por defecto.',
  )).toBeVisible();
  await expect(page.getByText('te deja gastar')).toHaveCount(0);
  await page.getByLabel('Idioma').selectOption('en');
  await page.getByRole('spinbutton', { name: 'New value: Jason, Cash' }).fill('25000');
  await expect(page.getByText('Enter a whole number from 0 to 20,000')).toBeVisible();
  await page.getByRole('spinbutton', { name: 'New value: Jason, Cash' }).fill('5000');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({
    money: [{ id: '0:912:bank', to: 'max' }, { id: '0:921:savings', to: 'max' }, { id: '0:970:cash', value: 5000 }],
  });
});

test('money: a value replaced by a later edit no longer blocks saving', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Money' }).click();
  await page.getByRole('spinbutton', { name: 'New value: Jason, Cash' }).fill('99999');
  await page.getByRole('button', { name: 'To max: Family, Bank' }).click();
  await expect(page.getByRole('spinbutton', { name: 'New value: Jason, Cash' })).toHaveValue('150');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ money: [{ id: '0:912:bank', to: 'max' }] });
});

test('stats: an invalid value hidden by a new search no longer blocks saving', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Stats' }).click();
  await page.getByRole('switch', { name: /advanced/i }).check();
  await page.getByRole('spinbutton', { name: 'Workouts done' }).fill('1.5');
  await page.getByRole('searchbox', { name: 'Search stats' }).fill('weapon 1');
  await expect(page.getByRole('spinbutton', { name: 'Workouts done' })).toHaveCount(0);
  await page.getByRole('spinbutton', { name: 'Kills with weapon 1', exact: true }).fill('7');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ advanced: true, stats: [{ key: 'sp1:kills_0', value: 7 }] });
});

test('money shows the BuckMe tier', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Money' }).click();
  await expect(page.getByText('BuckMe tier: Gold. The game raises the limit as the story goes on')).toBeVisible();
  await expect(page.getByText("Max is your BuckMe tier's limit for the bank, and the game's limit for savings and cash."))
    .toBeVisible();
  await expect(page.getByText("above your BuckMe tier's limit")).toHaveCount(0);
  await expect(page.getByText('BuckMe tier:')).toHaveCount(1);
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByText('Nivel de BuckMe: Oro. El juego sube el límite según avanza la historia')).toBeVisible();
});

test('money flags a bank above its tier limit', async ({ page }) => {
  await openSave(page, { bankAboveLimit: true });
  await page.getByRole('tab', { name: 'Money' }).click();
  const bank = page.getByRole('row', { name: /Family Bank/ });
  await expect(bank.getByRole('cell', { name: '650,000', exact: true })).toBeVisible();
  await expect(page.getByText(
    "This balance is above your BuckMe tier's limit (500,000). The game may not let you spend the money above the limit.",
  )).toBeVisible();
  const backWithin = page.getByText('Setting a new bank amount puts it back within the limit.');
  await expect(backWithin).toBeVisible();
  // With extra stacks on, a new amount can stay above the tier's limit, so that sentence goes.
  await page.getByRole('switch', { name: /extra stacks/i }).check();
  await expect(backWithin).toHaveCount(0);
  await page.getByRole('switch', { name: /extra stacks/i }).uncheck();
  await expect(backWithin).toBeVisible();
  await page.getByRole('button', { name: 'To max: Family, Bank' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ money: [{ id: '0:912:bank', to: 'max' }] });
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByText(
    'Este saldo supera el límite de tu nivel de BuckMe (500.000). Puede que el juego no te deje gastar el dinero que pasa del límite.',
  )).toBeVisible();
  await expect(page.getByText('Al poner una cantidad nueva en el banco, vuelve a quedar dentro del límite.')).toBeVisible();
});

test('money: the bank input is described by its tier and above-limit lines', async ({ page }) => {
  await openSave(page, { bankAboveLimit: true });
  await page.getByRole('tab', { name: 'Money' }).click();
  await expect(page.getByRole('spinbutton', { name: 'New value: Family, Bank' }))
    .toHaveAccessibleDescription(/BuckMe tier: Gold\..*above your BuckMe tier's limit \(500,000\)/);
  // A balance with no note row names only its own messages, never a missing id.
  await expect(page.getByRole('spinbutton', { name: 'New value: Family, Savings' }))
    .toHaveAttribute('aria-describedby', 'money-msg-0_921_savings');
});

test('money: lowering the bank needs no warning about its limit', async ({ page }) => {
  // On engine 1.54.0 the bank's limit follows its BuckMe tier: lowering the bank leaves the limit and the tier as they
  // were (checked on temp copies of real saves).
  await openSave(page);
  await page.getByRole('tab', { name: 'Money' }).click();
  await page.getByRole('spinbutton', { name: 'New value: Family, Bank' }).fill('1100');
  await expect(page.locator('#money-msg-0_912_bank')).toBeEmpty();
  await expect(page.getByText('Lowering the bank')).toHaveCount(0);
});

test('money: retyping the listed amount of a bank above its tier limit is no change', async ({ page }) => {
  await openSave(page, { bankAboveLimit: true });
  await page.getByRole('tab', { name: 'Money' }).click();
  const bank = page.getByRole('spinbutton', { name: 'New value: Family, Bank' });
  const risk = page.getByTestId('risk-money');
  await bank.fill('400000');
  await expect(risk).toHaveText('Experimental');
  await bank.fill('650000');
  await expect(page.getByText('Enter a whole number from')).toHaveCount(0);
  await expect(bank).not.toHaveAttribute('aria-invalid', 'true');
  await expect(bank).not.toHaveClass(/is-invalid/);
  await expect(risk).toHaveText('Tested');
  await page.getByRole('spinbutton', { name: 'New value: Family, Savings' }).fill('600');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ money: [{ id: '0:921:savings', value: 600 }] });
});

test('money: the stacks switch raises the ceiling and is sent with the plan', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Money' }).click();
  await page.getByRole('switch', { name: /extra stacks/i }).check();
  await page.getByRole('button', { name: 'To max: Family, Bank' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ money: [{ id: '0:912:bank', to: 'max' }], moneyStacks: true });
});

test('characters: profile preset, health and armour', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Characters' }).click();
  await page.getByRole('button', { name: 'Clean score (0): Lucía' }).click();
  await expect(page.getByRole('spinbutton', { name: 'Criminal profile: Lucía' })).toHaveValue('0');
  await page.getByRole('spinbutton', { name: 'Criminal profile: Jason' }).fill('-40');
  await page.getByRole('spinbutton', { name: 'Health' }).fill('250');
  await page.getByRole('checkbox', { name: 'Fill armour' }).check();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({
    character: { profiles: { lucia: 0, jason: -40 }, health: 250, fullArmour: true },
  });
});

test('stuck strength shows the repair warning', async ({ page }) => {
  const warning = /^This character's strength or body value is out of step/;
  await openSave(page);
  await page.getByRole('tab', { name: 'Characters' }).click();
  await expect(page.getByText(warning)).toHaveCount(0);
  await openSave(page, { stuckJason: true });
  await page.getByRole('tab', { name: 'Characters' }).click();
  const jason = page.getByRole('region', { name: 'Jason' });
  await expect(jason.getByText(warning)).toHaveText("This character's strength or body value is out of step (set by "
    + 'Save Lab 1.0 or another editor). Max out attributes in this version sets it back within the game\'s top level '
    + 'and repairs the body value. Experimental: not tested on a PS5 yet.');
  await expect(page.getByText(warning)).toHaveCount(1);
  // The real value, above the top level, is shown as it is.
  await expect(jason.locator('.meter', { hasText: 'Strength' }).locator('.meter-value')).toHaveText('4/3');
  await page.getByRole('checkbox', { name: 'Max out attributes for both' }).check();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ character: { maxAttributes: true } });
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByText('La fuerza o el valor corporal de este personaje están descuadrados (los cambió Save Lab '
    + '1.0 u otro editor). Maximizar atributos en esta versión los devuelve al nivel máximo del juego y repara el valor '
    + 'corporal. Experimental: aún no se ha probado en una PS5.')).toBeVisible();
});

test('characters: the profile range comes from the engine limits', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Characters' }).click();
  await expect(page.getByText('A temperament score from -100 to 4.')).toBeVisible();
  await page.getByRole('spinbutton', { name: 'Criminal profile: Jason' }).fill('4');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ character: { profiles: { jason: 4 } } });
});

test('completion: tested parts preview now and after', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Completion' }).click();
  await page.getByRole('button', { name: 'Select tested parts' }).click();
  await expect(page.getByTestId('completion-after')).toHaveText('58.5%');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ completion: { parts: ['discovery', 'gyms', 'activities', 'fencing'] } });
});

test('stats: search, and edits only with the advanced switch', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Stats' }).click();
  await page.getByRole('searchbox', { name: 'Search stats' }).fill('WORKOUT');
  await expect(page.getByRole('row')).toHaveCount(3);
  const field = page.getByRole('spinbutton', { name: 'Workouts done' });
  await expect(field).toBeDisabled();
  await page.getByRole('switch', { name: /advanced/i }).check();
  await field.fill('30');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ advanced: true, stats: [{ key: 'sp0:workouts', value: 30 }] });
});

test('About shows the exact credit line in both languages', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'About' }).click();
  const panel = page.getByRole('tabpanel');
  await expect(panel).toContainText(CREDIT);
  await expect(panel).toContainText('not the official one');
  await expect(panel).toContainText('CoreyLyu76');
  await expect(panel).toContainText('EizoVoid');
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByRole('tabpanel')).toContainText(CREDIT);
  await expect(page.getByRole('contentinfo')).toContainText(CREDIT);
});

test('every control carries its risk label', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Money' }).click();
  await expect(page.getByTestId('risk-money')).toHaveText('Tested');
  await expect(page.getByTestId('risk-moneyStacks')).toHaveText('Experimental');
  await page.getByRole('tab', { name: 'Characters' }).click();
  for (const id of ['maxAttributes', 'health', 'fullArmour', 'profiles']) {
    await expect(page.getByTestId(`risk-${id}`)).toHaveText('Experimental');
  }
  await page.getByRole('tab', { name: 'Completion' }).click();
  await expect(page.getByTestId('risk-part-gyms')).toHaveText('Tested');
  await expect(page.getByTestId('risk-part-robberies')).toHaveText('Experimental');
});

test('the page makes no network requests', async ({ page }) => {
  const remote = [];
  page.on('request', request => { if (!request.url().startsWith('file:')) remote.push(request.url()); });
  await openSave(page);
  for (const name of ['Money', 'Cheats', 'Characters', 'Outfits', 'Completion', 'Stats', 'About']) {
    await page.getByRole('tab', { name }).click();
  }
  expect(remote).toEqual([]);
});

test('an invalid value on another tab does not block saving', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Characters' }).click();
  await page.getByRole('spinbutton', { name: 'Health' }).fill('999');
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('status')).toContainText('Saved');
  expect((await lastSave(page)).plan).toEqual({ cheats: 'all' });
});

test('a failing open dialog shows an error', async ({ page }) => {
  await start(page, { chooseFileError: 'dialog broke' });
  await page.getByRole('button', { name: 'Open save' }).click();
  await expect(page.getByRole('alert')).toContainText('dialog broke');
  await expect(page.getByRole('button', { name: 'Open save' })).toBeEnabled();
});

test('a failing open dialog while editing keeps the loaded save and its edits', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await expect(page.locator('.save-count')).toHaveText('1 change');
  await page.evaluate(() => { window.__fakeBridgeOptions.chooseFileError = 'dialog broke'; });
  await page.getByRole('button', { name: 'Open another' }).click();
  await expect(page.getByRole('status')).toContainText('dialog broke');
  await expect(page.getByRole('tab', { name: 'Cheats' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Open save' })).toHaveCount(0);
  await expect(page.locator('.save-count')).toHaveText('1 change');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('status')).toContainText('Saved');
  expect((await lastSave(page)).plan).toEqual({ cheats: 'all' });
});

test('a failing drop shows an error', async ({ page }) => {
  await start(page, { pathForFileError: 'drop broke' });
  const transfer = await page.evaluateHandle(() => {
    const data = new DataTransfer();
    data.items.add(new File(['x'], 'story.jsav'));
    return data;
  });
  await page.locator('.dropzone').dispatchEvent('drop', { dataTransfer: transfer });
  await expect(page.getByRole('alert')).toContainText('drop broke');
});

test('a dropped file opens', async ({ page }) => {
  await start(page);
  const transfer = await page.evaluateHandle(() => {
    const data = new DataTransfer();
    data.items.add(new File(['x'], 'story.jsav'));
    return data;
  });
  await page.locator('.dropzone').dispatchEvent('drop', { dataTransfer: transfer });
  await expect(page.getByRole('tab', { name: 'Overview' })).toBeVisible();
});

test('a failing save dialog shows an error and saving can be retried', async ({ page }) => {
  await openSave(page, { chooseOutputError: 'save dialog broke' });
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('status')).toContainText('save dialog broke');
  await expect(page.getByRole('button', { name: 'Save edited copy' })).toBeEnabled();
  expect(await lastSave(page)).toBeNull();
});

test('a double click opens one save dialog', async ({ page }) => {
  await openSave(page, { chooseOutputDelay: 300 });
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).dblclick();
  await expect(page.getByRole('status')).toContainText('Saved');
  expect(await page.evaluate(() => window.__fakeBridge.chooseOutputCalls)).toBe(1);
});

// ---------------------------------------------------------------- 1.0.0 release fixes

const FRIENDLY = "This isn't a decrypted GTA VI story save";

test('an engine failure while opening shows the friendly error with its details', async ({ page }) => {
  await start(page, { openError: 'engine_process' });
  await page.getByRole('button', { name: 'Open save' }).click();
  await expect(page.getByRole('alert')).toContainText(FRIENDLY);
  await expect(page.getByRole('alert')).toContainText('Details: The engine could not process the copy');
  await expect(page.getByRole('tab')).toHaveCount(0);
});

test('an unexpected service failure while opening shows the friendly error with its details', async ({ page }) => {
  await start(page, { openInternalError: 'Internal error: KeyError: sections' });
  await page.getByRole('button', { name: 'Open save' }).click();
  await expect(page.getByRole('alert')).toContainText(FRIENDLY);
  await expect(page.getByRole('alert')).toContainText('Details: Internal error: KeyError: sections');
  await expect(page.getByRole('tab')).toHaveCount(0);
});

test('a failing open dialog does not blame the file', async ({ page }) => {
  await start(page, { chooseFileError: 'dialog broke' });
  await page.getByRole('button', { name: 'Open save' }).click();
  await expect(page.getByRole('alert')).toContainText('dialog broke');
  await expect(page.getByRole('alert')).not.toContainText(FRIENDLY);
});

test('a failing stats call shows its error and a Retry button', async ({ page }) => {
  await openSave(page, { statsErrorOnce: 'stats broke' });
  await page.getByRole('tab', { name: 'Stats' }).click();
  const panel = page.getByRole('tabpanel');
  await expect(panel).toContainText('stats broke');
  await expect(panel).not.toContainText('Not available for this save');
  await page.getByRole('button', { name: 'Retry' }).click();
  await expect(page.getByRole('spinbutton', { name: 'Workouts done' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Retry' })).toHaveCount(0);
});

test('stats replies for the previous file are ignored after opening another', async ({ page }) => {
  await openSave(page, { statsDelayFirstOpen: 400, tagStatsWithOpen: true });
  await page.getByRole('tab', { name: 'Stats' }).click();
  await page.getByRole('button', { name: 'Open another' }).click();
  await expect(page.getByRole('tab', { name: 'Overview' })).toHaveAttribute('aria-selected', 'true');
  await page.waitForTimeout(600);
  await page.getByRole('tab', { name: 'Stats' }).click();
  await expect(page.getByRole('spinbutton', { name: 'Workouts done (file 2)' })).toBeVisible();
  await expect(page.getByText('(file 1)')).toHaveCount(0);
});

test('a completion preview for the previous file is ignored after opening another', async ({ page }) => {
  await openSave(page, { previewDelayFirstOpen: 400 });
  await page.getByRole('tab', { name: 'Completion' }).click();
  await page.getByRole('button', { name: 'Select tested parts' }).click();
  await page.getByRole('button', { name: 'Open another' }).click();
  await expect(page.getByRole('tab', { name: 'Overview' })).toHaveAttribute('aria-selected', 'true');
  await page.waitForTimeout(600);
  await page.getByRole('tab', { name: 'Completion' }).click();
  await expect(page.getByTestId('completion-after')).toHaveText('—');
});

test('a failed completion preview for the previous file leaves no error behind', async ({ page }) => {
  await openSave(page, { previewDelayFirstOpen: 400, previewErrorFirstOpen: true });
  await page.getByRole('tab', { name: 'Completion' }).click();
  await page.getByRole('button', { name: 'Select tested parts' }).click();
  await page.getByRole('button', { name: 'Open another' }).click();
  await expect(page.getByRole('tab', { name: 'Overview' })).toHaveAttribute('aria-selected', 'true');
  await page.waitForTimeout(600);
  await expect(page.getByRole('status')).toHaveText('');
});

test('the Money heading reads Experimental while extra stacks are on', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Money' }).click();
  await expect(page.getByTestId('risk-money')).toHaveText('Tested');
  await page.getByRole('switch', { name: /extra stacks/i }).check();
  await expect(page.getByTestId('risk-money')).toHaveText('Experimental');
  await page.getByRole('switch', { name: /extra stacks/i }).uncheck();
  await expect(page.getByTestId('risk-money')).toHaveText('Tested');
});

test('the Money heading reads Experimental while an edit targets a bank above its tier limit', async ({ page }) => {
  await openSave(page, { bankAboveLimit: true });
  await page.getByRole('tab', { name: 'Money' }).click();
  const risk = page.getByTestId('risk-money');
  await expect(risk).toHaveText('Tested');
  await page.getByRole('spinbutton', { name: 'New value: Family, Savings' }).fill('600');
  await expect(risk).toHaveText('Tested');
  const bank = page.getByRole('spinbutton', { name: 'New value: Family, Bank' });
  await bank.fill('400000');
  await expect(risk).toHaveText('Experimental');
  await expect(bank).toBeFocused();
  await bank.fill('');
  await expect(risk).toHaveText('Tested');
  await page.getByRole('button', { name: 'To max: Family, Bank' }).click();
  await expect(risk).toHaveText('Experimental');
});

test('the Money heading stays Tested for a bank edit within its tier limit', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Money' }).click();
  await page.getByRole('spinbutton', { name: 'New value: Family, Bank' }).fill('1100');
  await page.getByRole('button', { name: 'To max: Family, Bank' }).click();
  await expect(page.getByTestId('risk-money')).toHaveText('Tested');
});

test('the footer says this is a modified version not endorsed by NotHGM, in both languages', async ({ page }) => {
  await start(page);
  const footer = page.getByRole('contentinfo');
  await expect(footer).toContainText(CREDIT);
  await expect(footer).toContainText('not the official one, and not endorsed by NotHGM');
  await page.getByLabel('Language').selectOption('es');
  await expect(footer).toContainText(CREDIT);
  await expect(footer).toContainText('no la oficial, y NotHGM no la respalda');
});

test('keyboard focus stays on the control after the page redraws', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Money' }).click();
  for (const name of ['To max: Family, Bank', 'All to max']) {
    const button = page.getByRole('button', { name });
    await button.focus();
    await page.keyboard.press('Enter');
    await expect(button).toBeFocused();
  }
  const stacks = page.getByRole('switch', { name: /extra stacks/i });
  await stacks.focus();
  await page.keyboard.press('Space');
  await expect(stacks).toBeChecked();
  await expect(stacks).toBeFocused();
  await page.getByRole('tab', { name: 'Cheats' }).click();
  const all = page.getByRole('button', { name: 'Unlock every cheat listed' });
  await all.focus();
  await page.keyboard.press('Enter');
  await expect(all).toBeFocused();
  await page.getByRole('tab', { name: 'Completion' }).click();
  const tested = page.getByRole('button', { name: 'Select tested parts' });
  await tested.focus();
  await page.keyboard.press('Enter');
  await expect(tested).toBeFocused();
});

test('the save message follows a language switch', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('status')).toContainText('Saved to');
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByRole('status')).toContainText('Guardado en');
  await expect(page.getByRole('status')).not.toContainText('Saved to');
});

test('"Use cheats before finishing the story" waits until a cheat is picked', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Cheats' }).click();
  const before = page.getByRole('switch', { name: 'Use cheats before finishing the story' });
  await expect(before).toBeDisabled();
  await expect(page.getByText('Pick at least one cheat first')).toBeVisible();
  await page.getByRole('checkbox', { name: /^Cheat 10\b/ }).check();
  await expect(before).toBeEnabled();
  await before.check();
  await page.getByRole('checkbox', { name: /^Cheat 10\b/ }).uncheck();
  await expect(before).toBeDisabled();
  await expect(before).not.toBeChecked();
  await expect(page.locator('.save-count')).toHaveText('No changes yet');
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await before.check();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ cheats: 'all', allowBeforeEnding: true });
});

test('every UI string is used by the page', async () => {
  const { readFileSync } = await import('node:fs');
  const app = readFileSync(path.join(ROOT, 'ui', 'app.js'), 'utf8');
  const html = readFileSync(path.join(ROOT, 'ui', 'index.html'), 'utf8');
  const dynamic = [...app.matchAll(/`([a-z]+\.)\$\{/g)].map(match => match[1]);
  const unused = Object.keys(JSON.parse(readFileSync(path.join(ROOT, 'ui', 'i18n', 'en.json'), 'utf8')))
    .filter(key => !app.includes(`'${key}'`) && !html.includes(`"${key}"`) && !dynamic.some(p => key.startsWith(p)));
  expect(unused).toEqual([]);
});

test('an existing file picked in the save dialog is refused before anything is saved', async ({ page }) => {
  await openSave(page, { chooseOutputExists: true });
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('status')).toContainText('That file already exists. Choose a new name');
  expect(await page.evaluate(() => window.__fakeBridge.saveAttempts)).toBe(0);
  await expect(page.getByRole('button', { name: 'Save edited copy' })).toBeEnabled();
});

// --- final review round 1 ---------------------------------------------------------------------------------------

async function saveCheats(page) {
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
}

test('an output folder the service cannot write to is a clear refusal, in both languages', async ({ page }) => {
  await openSave(page, { saveError: 'output_folder' });
  await saveCheats(page);
  const status = page.getByRole('status');
  await expect(status).toContainText("Save Lab can't create the file in that folder");
  await expect(status).not.toContainText('Something went wrong');
  await page.getByLabel('Language').selectOption('es');
  await expect(status).toContainText('Save Lab no puede crear el archivo en esa carpeta');
});

test('a LabError the page has no copy for shows the service message, not "Something went wrong"', async ({ page }) => {
  await openSave(page, { saveError: 'money_verification' });
  await saveCheats(page);
  await expect(page.getByRole('status')).toHaveText('The balance 0:912:bank does not match the requested value.');
});

test('a bridge failure that is not a LabError still reads "Something went wrong"', async ({ page }) => {
  await openSave(page, { chooseOutputError: 'dialog broke' });
  await saveCheats(page);
  await expect(page.getByRole('status')).toContainText('Something went wrong: dialog broke');
});

test('an unreadable file says so instead of blaming its format', async ({ page }) => {
  await start(page, { openError: 'input_unreadable' });
  await page.getByRole('button', { name: 'Open save' }).click();
  await expect(page.getByRole('alert')).toContainText("Save Lab couldn't read that file");
  await expect(page.getByRole('alert')).not.toContainText(FRIENDLY);
});

for (const key of ['service_unavailable', 'service_exited']) {
  test(`a ${key} editor service asks for a restart and does not blame the file`, async ({ page }) => {
    await start(page, { openShellError: key });
    await page.getByRole('button', { name: 'Open save' }).click();
    const alert = page.getByRole('alert');
    await expect(alert).toContainText('Restart GTA VI Save Lab');
    await expect(alert).toContainText('reinstall it');
    await expect(alert).not.toContainText(FRIENDLY);
    await expect(alert).not.toContainText('Traceback');
    await page.getByLabel('Language').selectOption('es');
    await expect(page.getByRole('alert')).toContainText('Reinicia GTA VI Save Lab');
  });
}

test('a drive without hard links names the file system as the cause', async ({ page }) => {
  await openSave(page, { saveError: 'output_filesystem' });
  await saveCheats(page);
  await expect(page.getByRole('status')).toContainText('exFAT or FAT32');
  await expect(page.getByRole('status')).not.toContainText("can't write in that folder");
});

test('the raw stats hint says raw edits are not confirmed', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Stats' }).click();
  await expect(page.getByRole('tabpanel')).toContainText("Raw edits aren't confirmed in game and can break a save");
});

// What the engine's readers return when a section's layout isn't recognised (growth.read, levels.read, player.read).
const PROBLEM_SECTIONS = {
  capacities: { max: 100, problem: 'layout_changed', characters: [] },
  levels: { max: { muscle: 4, cardio: 3, focus: 3 }, problem: 'levels_layout', risk: 'experimental', characters: [
    { key: 'lucia', name: 'Lucia', levels: {} }, { key: 'jason', name: 'Jason', levels: {} }] },
  players: { lucia: { profile: null, skills: null }, jason: { profile: null, skills: null } },
};

test('a cheat table the engine cannot read leaves only Cheats unavailable, and the rest still saves', async ({ page }) => {
  // Engine v1.54.0: the service reports cheats as unavailable (cheats_layout) and keeps the save open and editable.
  await openSave(page, { sections: { cheats: { available: false, reason: 'cheats_unavailable' } } });
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await expect(page.getByRole('tabpanel')).toContainText('Not available for this save');
  await expect(page.getByRole('button', { name: 'Unlock every cheat listed' })).toHaveCount(0);
  await page.getByRole('tab', { name: 'Characters' }).click();
  await page.getByRole('checkbox', { name: 'Fill armour' }).check();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ character: { fullArmour: true } });
  await expect(page.getByRole('status')).toContainText('Saved');
});

test('characters: unreadable attributes and profiles offer no edits, and the rest still saves', async ({ page }) => {
  await openSave(page, { sections: PROBLEM_SECTIONS });
  await page.getByRole('tab', { name: 'Characters' }).click();
  await expect(page.getByTestId('risk-maxAttributes')).toBeVisible();
  await expect(page.getByRole('checkbox', { name: 'Max out attributes for both' })).toHaveCount(0);
  await expect(page.getByRole('spinbutton', { name: /Criminal profile/ })).toHaveCount(0);
  await expect(page.getByRole('button', { name: /Clean score \(0\)/ })).toHaveCount(0);
  await expect(page.getByRole('tabpanel').getByText('Not available for this save')).toHaveCount(6);
  await page.getByRole('checkbox', { name: 'Fill armour' }).check();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ character: { fullArmour: true } });
});

test('characters: max out attributes needs capacities, levels and skills of both players', async ({ page }) => {
  for (const sections of [
    { capacities: { available: false, reason: 'section_unavailable' } },
    { levels: { ...PROBLEM_SECTIONS.levels, problem: null, characters: [
      { key: 'lucia', name: 'Lucia', levels: { muscle: { value: 1, stat: 1, max: 4 } } },
      { key: 'jason', name: 'Jason', levels: {} }] } },
    { players: { lucia: { profile: -25, skills: [20, 20, 20, 20, 20, 20, 20, 20] }, jason: { profile: -12.5, skills: null } } },
    // growth._inspect leaves out a capacity it can't read (problem stays null), and growth.apply then refuses the plan.
    { capacities: { max: 100, problem: null, characters: ['lucia', 'jason'].map(key => ({ key, name: key,
      capacities: Object.fromEntries(['healthmax', 'staminamax', 'meleestaminamax']
        .map(k => [k, { value: 40, label: k, max: 100, consistent: true }])) })) } },
    { levels: { ...PROBLEM_SECTIONS.levels, problem: null, characters: ['lucia', 'jason'].map(key => ({ key, name: key,
      levels: { muscle: { value: 1, stat: 1, max: 4 }, cardio: { value: 1, stat: 1, max: 3 } } })) } },
  ]) {
    await openSave(page, { sections });
    await page.getByRole('tab', { name: 'Characters' }).click();
    await expect(page.getByRole('checkbox', { name: 'Max out attributes for both' }), JSON.stringify(sections)).toHaveCount(0);
  }
  await openSave(page);
  await page.getByRole('tab', { name: 'Characters' }).click();
  await expect(page.getByRole('checkbox', { name: 'Max out attributes for both' })).toBeEnabled();
});

test('characters: one unreadable profile leaves the other player editable', async ({ page }) => {
  await openSave(page, { sections: { players: {
    lucia: { profile: null, skills: [20, 20, 20, 20, 20, 20, 20, 20] },
    jason: { profile: -12.5, skills: [40, 40, 40, 40, 40, 40, 40, 40] } } } });
  await page.getByRole('tab', { name: 'Characters' }).click();
  await expect(page.getByRole('spinbutton', { name: 'Criminal profile: Lucía' })).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Clean score (0): Lucía' })).toHaveCount(0);
  await expect(page.getByTestId('profile-unavailable-lucia')).toHaveText('Not available for this save');
  await page.getByRole('button', { name: 'Clean score (0): Jason' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ character: { profiles: { jason: 0 } } });
});

test('stats: a double click on Show more loads the next page once', async ({ page }) => {
  await openSave(page, { statsDelay: 400 });
  await page.getByRole('tab', { name: 'Stats' }).click();
  await page.getByRole('button', { name: 'Show more' }).dblclick();
  await expect(page.getByText('Showing 144 of 144')).toBeVisible();
  await page.waitForTimeout(600);
  await expect(page.getByText('Showing 144 of 144')).toBeVisible();
  await expect(page.getByRole('row')).toHaveCount(145);
  expect(await page.evaluate(() => window.__fakeBridge.calls.filter(c => c.method === 'stats').length)).toBe(2);
});

test('stats: the focus stays on Show more after the next page loads', async ({ page }) => {
  await openSave(page, { statsDelay: 200, statsRows: 240 });
  await page.getByRole('tab', { name: 'Stats' }).click();
  await page.getByRole('button', { name: 'Show more' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByText('Showing 200 of 244')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Show more' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByText('Showing 244 of 244')).toBeVisible();
  await expect(page.getByText('Showing 244 of 244')).toBeFocused();
});

test('Open another waits for a save in progress, so its result stays on screen', async ({ page }) => {
  for (const [options, result] of [[{ saveDelay: 800 }, 'Saved to'],
    [{ saveDelay: 800, saveError: 'money_verification' }, 'does not match the requested value']]) {
    await openSave(page, options);
    await saveCheats(page);
    const another = page.getByRole('button', { name: 'Open another' });
    await expect(page.getByRole('button', { name: 'Saving…' })).toBeVisible();
    await expect(another).toBeDisabled();
    await another.click({ force: true });
    await expect(page.getByRole('status')).toContainText(result);
    await expect(another).toBeEnabled();
    expect(await page.evaluate(() => window.__fakeBridge.opens)).toBe(1);
  }
});

test('the Cheats tab warns that using a cheat turns off saving and trophies', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await expect(page.getByText('turns off saving and trophies for that session')).toBeVisible();
  await page.getByRole('combobox').first().selectOption('es');
  await expect(page.getByText('desactiva el guardado y los trofeos')).toBeVisible();
});

// ---------------------------------------------------------------- outfits

const CHANGES_UNLOCKS_EN = "Not offered on this save: adding it would also change the game's unlock lists, which Save Lab "
  + "doesn't do yet.";
const CHANGES_UNLOCKS_ES = 'No disponible en esta partida: añadirlo cambiaría también las listas de desbloqueo del juego, '
  + 'y Save Lab aún no lo hace.';

async function openOutfits(page, options = {}) {
  await openSave(page, options);
  await page.getByRole('tab', { name: 'Outfits' }).click();
}

const character = (page, name) => page.getByRole('region', { name });

test('outfits tab lists tested outfits per character', async ({ page }) => {
  await openOutfits(page);
  const tabs = await page.getByRole('tab').allTextContents();
  expect(tabs.indexOf('Outfits')).toBe(tabs.indexOf('Characters') + 1);
  expect(tabs.indexOf('Completion')).toBe(tabs.indexOf('Outfits') + 1);
  const lucia = character(page, 'Lucía');
  await expect(lucia.getByText('2 of 10 saved-outfit slots free · 1 emptied by the game')).toBeVisible();
  await expect(lucia.getByRole('checkbox', { name: 'Dock Worker (hood up)' })).toBeEnabled();
  await expect(lucia.getByRole('checkbox', { name: 'Dock Worker (hood down)' })).toBeEnabled();
  await expect(lucia.getByRole('checkbox', { name: 'Beach Day' })).toBeEnabled();
  const held = lucia.getByRole('checkbox', { name: 'Night Shift', exact: true });
  await expect(held).toBeDisabled();
  await expect(held).toBeChecked();
  await expect(held).toHaveAccessibleDescription('In this save');
  // Saved slots keep the report's numbers; the worn one has no Remove toggle.
  await expect(lucia.getByRole('checkbox', { name: 'Remove slot 3 (Lucía): Gym Kit' })).toBeEnabled();
  await expect(lucia.getByRole('checkbox', { name: /Remove slot 2 / })).toHaveCount(0);
  await expect(lucia.getByText('Worn now')).toBeVisible();
  const jason = character(page, 'Jason');
  await expect(jason.getByText('0 of 10 saved-outfit slots free')).toBeVisible();
  await expect(jason.getByText('emptied by the game')).toHaveCount(0);
  await expect(jason.getByRole('checkbox', { name: 'Work Boots' })).toBeDisabled();
  await expect(jason.getByRole('checkbox', { name: 'Marina Run' })).toBeDisabled();
  await expect(page.getByTestId('risk-outfits')).toHaveText('Tested');
  await expect(page.getByText("Outfit names are the game's own English names")).toHaveCount(0);
});

test('ticking beyond free room is disabled with the reason', async ({ page }) => {
  await openOutfits(page);
  const lucia = character(page, 'Lucía');
  await lucia.getByRole('checkbox', { name: 'Dock Worker (hood up)' }).check();
  await lucia.getByRole('checkbox', { name: 'Beach Day' }).check();
  const third = lucia.getByRole('checkbox', { name: 'Dock Worker (hood down)' });
  await expect(third).toBeDisabled();
  await expect(third).toHaveAccessibleDescription(
    'No free slot left. Untick an outfit, or remove a saved outfit to make room.');
  // Both adds go into the truly empty slots, in the save's order, never the leftover (slot 4).
  await expect(lucia.getByText('Goes into slot 5')).toBeVisible();
  await expect(lucia.getByText('Goes into slot 8')).toBeVisible();
  await expect(page.getByTestId('risk-outfits')).toHaveText('Tested');
  await expect(page.getByTestId('risk-outfit-l-dock-up')).toHaveText('Tested');
  await expect(page.getByTestId('risk-outfit-l-beach')).toHaveText('Tested');
  await lucia.getByRole('checkbox', { name: 'Beach Day' }).uncheck();
  await expect(third).toBeEnabled();
  await expect(page.locator('.save-count')).toHaveText('1 change');
});

test('an outfit whose add would change the unlock lists is not offered, with the reason', async ({ page }) => {
  await openOutfits(page);
  const box = character(page, 'Lucía').getByRole('checkbox', { name: 'Road Trip' });
  await expect(box).toBeDisabled();
  await expect(box).not.toBeChecked();
  await expect(box).toHaveAccessibleDescription(CHANGES_UNLOCKS_EN);
  await expect(page.getByText(CHANGES_UNLOCKS_EN)).toBeVisible();
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByText(CHANGES_UNLOCKS_ES)).toBeVisible();
});

test('an add into a leftover shows an Experimental badge', async ({ page }) => {
  await openOutfits(page, { outfitsLeftoverRoom: true });
  const lucia = character(page, 'Lucía');
  await lucia.getByRole('checkbox', { name: 'Dock Worker (hood up)' }).check();
  await expect(page.getByTestId('risk-outfits')).toHaveText('Tested');
  await lucia.getByRole('checkbox', { name: 'Beach Day' }).check();
  // Catalogue order decides: the first add takes the truly empty slot 5, the second the leftover in slot 4.
  await expect(page.getByTestId('risk-outfit-l-dock-up')).toHaveText('Tested');
  await expect(page.getByTestId('risk-outfit-l-beach')).toHaveText('Experimental');
  await expect(lucia.getByText('Goes into slot 4, which the game emptied')).toBeVisible();
  await expect(page.getByTestId('risk-outfits')).toHaveText('Experimental');
});

test('remove marks the edit Experimental', async ({ page }) => {
  await openOutfits(page);
  await character(page, 'Lucía').getByRole('checkbox', { name: 'Remove slot 3 (Lucía): Gym Kit' }).check();
  await expect(page.getByTestId('risk-outfits')).toHaveText('Experimental');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ outfits: { lucia: { add: [], clear: ['880274e1'] } } });
});

test('an add into a cleared slot is a replace and Experimental', async ({ page }) => {
  await openOutfits(page);
  const jason = character(page, 'Jason');
  const boots = jason.getByRole('checkbox', { name: 'Work Boots' });
  await expect(boots).toHaveAccessibleDescription(
    'No free slot left. Untick an outfit, or remove a saved outfit to make room.');
  await jason.getByRole('checkbox', { name: 'Remove slot 3 (Jason): Fishing Day' }).check();
  await boots.check();
  await expect(jason.getByText('Replaces the outfit in slot 3')).toBeVisible();
  await expect(page.getByTestId('risk-outfit-j-boots')).toHaveText('Experimental');
  await expect(jason.getByRole('checkbox', { name: 'Marina Run' })).toBeDisabled();
  await expect(page.getByTestId('risk-outfits')).toHaveText('Experimental');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ outfits: { jason: { add: ['j-boots'], clear: ['880274e1'] } } });
});

test('unticking a Remove drops the adds that no longer fit', async ({ page }) => {
  await openOutfits(page);
  const jason = character(page, 'Jason');
  const remove = jason.getByRole('checkbox', { name: 'Remove slot 3 (Jason): Fishing Day' });
  await remove.check();
  await jason.getByRole('checkbox', { name: 'Work Boots' }).check();
  await remove.uncheck();
  await expect(jason.getByRole('checkbox', { name: 'Work Boots' })).not.toBeChecked();
  await expect(page.locator('.save-count')).toHaveText('No changes yet');
});

test('outfits plan is sent', async ({ page }) => {
  await openOutfits(page);
  const lucia = character(page, 'Lucía');
  // Ticked out of catalogue order: the plan lists the adds in the catalogue's order and the clears in the save's.
  await lucia.getByRole('checkbox', { name: 'Beach Day' }).check();
  await lucia.getByRole('checkbox', { name: 'Remove slot 7 (Lucía): Outfit' }).check();
  await lucia.getByRole('checkbox', { name: 'Remove slot 3 (Lucía): Gym Kit' }).check();
  await lucia.getByRole('checkbox', { name: 'Dock Worker (hood up)' }).check();
  await expect(page.locator('.save-count')).toHaveText('4 changes');
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({
    outfits: { lucia: { add: ['l-dock-up', 'l-beach'], clear: ['880274e1', 'ca6379ea'] } },
  });
});

test('outfits problem shows not available for that character only', async ({ page }) => {
  await openOutfits(page, { outfitsProblem: true });
  await expect(character(page, 'Jason')).toContainText('Not available for this save');
  await expect(character(page, 'Jason').getByRole('checkbox')).toHaveCount(0);
  const lucia = character(page, 'Lucía');
  await expect(lucia).not.toContainText('Not available for this save');
  await lucia.getByRole('checkbox', { name: 'Beach Day' }).check();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ outfits: { lucia: { add: ['l-beach'], clear: [] } } });
});

test('an outfits section the engine cannot read is unavailable on its own', async ({ page }) => {
  await openOutfits(page, { unavailable: ['outfits'] });
  await expect(page.getByRole('tabpanel')).toContainText('Not available for this save');
  await expect(page.getByRole('tabpanel').getByRole('checkbox')).toHaveCount(0);
  await page.getByRole('tab', { name: 'Cheats' }).click();
  await page.getByRole('button', { name: 'Unlock every cheat listed' }).click();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  expect((await lastSave(page)).plan).toEqual({ cheats: 'all' });
});

test('outfits: Spanish labels', async ({ page }) => {
  await openOutfits(page, { outfitsLeftoverRoom: true });
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByRole('tab', { name: 'Conjuntos' })).toHaveAttribute('aria-selected', 'true');
  await expect(page.getByText('Los nombres de los conjuntos son los del juego, en inglés.')).toBeVisible();
  const lucia = character(page, 'Lucía');
  await expect(lucia.getByText('2 de 10 huecos de conjuntos guardados libres · vaciados por el juego: 1')).toBeVisible();
  // Names stay the game's English ones; the game's default name reads "Conjunto".
  await expect(lucia.getByRole('checkbox', { name: 'Ya está en esta partida' })).toHaveCount(0);
  await expect(lucia.getByRole('checkbox', { name: 'Night Shift', exact: true })).toHaveAccessibleDescription('Ya está en esta partida');
  await expect(lucia.getByRole('checkbox', { name: 'Quitar hueco 7 (Lucía): Conjunto' })).toBeEnabled();
  await expect(lucia.getByText('Puesto ahora')).toBeVisible();
  await lucia.getByRole('checkbox', { name: 'Dock Worker (hood up)' }).check();
  await lucia.getByRole('checkbox', { name: 'Beach Day' }).check();
  await expect(lucia.getByText('Va al hueco 5', { exact: true })).toBeVisible();
  await expect(lucia.getByText('Va al hueco 4, que vació el juego')).toBeVisible();
  await expect(page.getByTestId('risk-outfits')).toHaveText('Experimental');
  await expect(lucia.getByRole('checkbox', { name: 'Dock Worker (hood down)' })).toHaveAccessibleDescription(
    'No quedan huecos libres. Desmarca un conjunto o quita un conjunto guardado para hacer sitio.');
  await expect(character(page, 'Jason').getByText('0 de 10 huecos de conjuntos guardados libres')).toBeVisible();
  await character(page, 'Jason').getByRole('checkbox', { name: 'Quitar hueco 3 (Jason): Fishing Day' }).check();
  await character(page, 'Jason').getByRole('checkbox', { name: 'Work Boots' }).check();
  await expect(character(page, 'Jason').getByText('Sustituye al conjunto del hueco 3')).toBeVisible();
});

test('outfits: keyboard focus stays on a ticked outfit after the page redraws', async ({ page }) => {
  await openOutfits(page);
  const box = character(page, 'Lucía').getByRole('checkbox', { name: 'Beach Day' });
  await box.focus();
  await page.keyboard.press('Space');
  await expect(box).toBeChecked();
  await expect(box).toBeFocused();
  const remove = character(page, 'Lucía').getByRole('checkbox', { name: 'Remove slot 3 (Lucía): Gym Kit' });
  await remove.focus();
  await page.keyboard.press('Space');
  await expect(remove).toBeChecked();
  await expect(remove).toBeFocused();
});

const REPO = 'https://github.com/htsecurity/GTA-VI-Save-Lab';
const STEPS_EN = `${REPO}#load-the-edited-save-on-your-ps5--step-by-step`;
const STEPS_ES = `${REPO}/blob/main/README.es.md#carga-la-partida-editada-en-tu-ps5-paso-a-paso`;

// Links open in the user's browser through the desktop shell's allowlist: a new window, never the app's own.
async function expectExternal(link, href) {
  await expect(link).toHaveAttribute('href', href);
  await expect(link).toHaveAttribute('target', '_blank');
  await expect(link).toHaveAttribute('rel', 'noopener noreferrer');
}

test('after-save panel shows next steps', async ({ page }) => {
  await openSave(page);
  await saveCheats(page);
  await expect(page.getByRole('status')).toContainText('Saved to /Users/tester/GTA VI/story-edited.jsav');
  const panel = page.getByRole('region', { name: 'What to do next' });
  await expect(panel).toBeVisible();
  await expectExternal(panel.getByRole('link', { name: 'Next: put it back on your PS5 with GarlicTransfer' }), STEPS_EN);
  await expectExternal(panel.getByRole('link', { name: 'Did it work on your PS5? Tell us' }),
    `${REPO}/issues/new?template=worked.yml`);
  await expect(panel).toContainText('If Save Lab helped you, a star helps other players find it.');
  await expect(panel).not.toContainText('null');
  await expectExternal(panel.getByRole('link', { name: 'GTA VI Save Lab on GitHub' }), REPO);
  await panel.getByRole('button', { name: 'Show in folder' }).click();
  expect(await page.evaluate(() => window.__fakeBridge.shownInFolder)).toEqual(['/Users/tester/GTA VI/story-edited.jsav']);
  await page.getByLabel('Language').selectOption('es');
  const panelEs = page.getByRole('region', { name: 'Qué hacer ahora' });
  await expectExternal(panelEs.getByRole('link', { name: 'Siguiente: devuélvela a tu PS5 con GarlicTransfer' }), STEPS_ES);
  await expect(panelEs).toContainText('Si te ha servido, una estrella ayuda a que otros jugadores lo encuentren.');
  await expect(panelEs.getByRole('button', { name: 'Mostrar en la carpeta' })).toBeVisible();
  await page.locator('#lang').selectOption('en');
  await page.getByRole('button', { name: 'Close' }).click();
  await expect(panel).toHaveCount(0);
  await expect(page.getByRole('status')).toContainText('Saved to');
});

test('the after-save panel is only for a save that worked, and goes with the next save or file', async ({ page }) => {
  await openSave(page, { saveError: 'output_folder' });
  await saveCheats(page);
  await expect(page.getByRole('status')).toContainText("can't create the file");
  await expect(page.getByRole('region', { name: 'What to do next' })).toHaveCount(0);
  await openSave(page, { saveDelay: 400 });
  await saveCheats(page);
  await expect(page.getByRole('region', { name: 'What to do next' })).toBeVisible();
  await page.getByRole('button', { name: 'Save edited copy' }).click();
  await expect(page.getByRole('region', { name: 'What to do next' })).toHaveCount(0);
  await expect(page.getByRole('region', { name: 'What to do next' })).toBeVisible();
  await page.getByRole('button', { name: 'Open another' }).click();
  await expect(page.getByRole('tab', { name: 'Overview' })).toBeVisible();
  await expect(page.getByRole('region', { name: 'What to do next' })).toHaveCount(0);
});

test('a refused Show in folder says so and keeps the saved message', async ({ page }) => {
  await openSave(page, { showInFolderError: true });
  await saveCheats(page);
  const panel = page.getByRole('region', { name: 'What to do next' });
  await panel.getByRole('button', { name: 'Show in folder' }).click();
  await expect(panel.getByRole('alert')).toHaveText('Only the file Save Lab just saved can be shown in its folder.');
  await expect(page.getByRole('status')).toContainText('Saved to');
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByRole('region', { name: 'Qué hacer ahora' }).getByRole('alert'))
    .toHaveText('Solo se puede mostrar en su carpeta el archivo que Save Lab acaba de guardar.');
});

test('about shows the version and allowed links', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'About' }).click();
  const panel = page.getByRole('tabpanel');
  await expect(panel.getByTestId('about-version')).toHaveText('Save Lab 1.1.0 · engine 1.54.0');
  await expectExternal(panel.getByRole('link', { name: 'GitHub', exact: true }), REPO);
  await expectExternal(panel.getByRole('link', { name: 'Check for updates' }), `${REPO}/releases/latest`);
  await expectExternal(panel.getByRole('link', { name: 'Report a problem' }), `${REPO}/issues/new/choose`);
  await expectExternal(panel.getByRole('link', { name: 'Source code' }), `${REPO}/tree/main`);
  await expectExternal(panel.getByRole('link', { name: CREDIT, exact: true }), 'https://github.com/NotHGM/save-garage');
  await expectExternal(panel.getByRole('link', { name: 'Support Save Garage' }), 'https://savegarage.dev/support');
  await expect(panel).toContainText('62 cheats');
  await expect(panel).toContainText('Save Garage v1.54.0 notes');
  await expect(panel).not.toContainText('1.36.2');
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByRole('tabpanel').getByTestId('about-version')).toHaveText('Save Lab 1.1.0 · motor 1.54.0');
  await expect(page.getByRole('tabpanel')).toContainText('62 trucos');
  await expect(page.getByRole('tabpanel')).toContainText('notas de Save Garage v1.54.0');
  await expectExternal(page.getByRole('link', { name: 'Apoya a Save Garage' }), 'https://savegarage.dev/support');
});

test('about without a hello reply shows no made-up version', async ({ page }) => {
  await openSave(page, { helloError: true });
  await page.getByRole('tab', { name: 'About' }).click();
  const panel = page.getByRole('tabpanel');
  await expect(panel.getByRole('link', { name: 'GitHub', exact: true })).toBeVisible();
  await expect(panel.getByTestId('about-version')).toHaveCount(0);
  await expect(panel).not.toContainText('1.36.2');
  await expect(panel).not.toContainText('{version}');
});

test('the Tested hint names the Save Garage v1.54.0 notes', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Completion' }).click();
  await expect(page.getByTestId('risk-part-gyms')).toHaveAttribute('title',
    'Seen working in game, or confirmed on a PS5 in the Save Garage v1.54.0 notes.');
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByTestId('risk-part-gyms')).toHaveAttribute('title',
    'Visto funcionando en el juego o confirmado en una PS5 según las notas de Save Garage v1.54.0.');
});

test('stats list never shows the word null', async ({ page }) => {
  await openSave(page, { statsRows: 10 });
  await page.getByRole('tab', { name: 'Stats' }).click();
  await expect(page.getByText('Showing 14 of 14')).toBeVisible();
  await expect(page.locator('#stats-body')).not.toContainText('null');
  expect(await page.locator('#stats-body').evaluate(node => [...node.childNodes].some(child => child.nodeType === 3)))
    .toBe(false);
});

test('other activities says it also unlocks menus in the game', async ({ page }) => {
  await openSave(page);
  await page.getByRole('tab', { name: 'Completion' }).click();
  const box = page.getByRole('checkbox', { name: 'Other activities', exact: true });
  await expect(box).toHaveAccessibleDescription(
    "It also unlocks the arcade games, race series and drone venues in the game's menus.");
  await page.getByLabel('Language').selectOption('es');
  await expect(page.getByRole('checkbox', { name: 'Otras actividades', exact: true })).toHaveAccessibleDescription(
    'También desbloquea los juegos arcade, las series de carreras y los recintos de drones en los menús del juego.');
});
