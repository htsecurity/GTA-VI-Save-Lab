// Electron main process: starts the bundled Python editor service and shows the local editor UI.
//   electron . [--smoke]   --smoke: check the editor page and the Save Garage NOTICE are bundled, start the service,
//                          call hello over stdio, open a temp file that is not a save and expect jsav_required (the
//                          service loads the hash-locked engine first, so this proves it loads; prints "smoke: engine
//                          ok"), then load the editor page in a hidden window and call hello through its
//                          window.saveLab (preload, IPC and sender guard), print both, exit 0 (1 on failure).
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { BrowserWindow, app, dialog, ipcMain, session, shell } from 'electron';

import {
  SMOKE_NOT_A_SAVE, ServiceClient, WEB_PREFERENCES, bridgeHandler, checkEngineLoads, chosenOutput, editorPageUrl,
  freeOutputPath, isAllowedExternal, isAllowedNavigation, missingResources, pythonExecutable, pythonPath, rememberSaved,
  runtimeTarget, serviceCaller, serviceSpawnSpec, showInFolderTarget,
} from './shell-core.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SMOKE = process.argv.includes('--smoke');
const SMOKE_TIMEOUT_MS = 30_000;

// Packaged: everything sits in resources. Development: the repo root, with Python from build/python/<target>.
const resourcesDir = app.isPackaged ? process.resourcesPath : path.resolve(HERE, '..');
const uiDir = path.join(resourcesDir, 'ui');
const editorPage = path.join(uiDir, 'index.html');
// Runs in the editor page; resolves to a plain object either way because a rejection loses the error's key.
const BRIDGE_HELLO = `Promise.resolve().then(() => window.saveLab.call('hello')).then(
  (result) => ({ ok: true, result }),
  (error) => ({ ok: false, key: error?.key ?? null, message: String(error?.message ?? error) }))`;

function bundledPython() {
  if (app.isPackaged) return pythonPath(resourcesDir, process.platform);
  const target = runtimeTarget(process.platform, process.arch);
  if (!target) throw new Error(`No bundled Python is published for ${process.platform}-${process.arch}.`);
  return pythonExecutable(path.join(resourcesDir, 'build', 'python', target), process.platform);
}

function startService() {
  const python = bundledPython();
  if (!existsSync(python)) {
    const hint = app.isPackaged ? 'Reinstall GTA VI Save Lab.'
      : `Run: node scripts/fetch-python.mjs ${runtimeTarget(process.platform, process.arch)}`;
    throw new Error(`The bundled Python was not found at ${python}. ${hint}`);
  }
  const spec = serviceSpawnSpec({ resourcesDir, python, platform: process.platform, env: process.env });
  return new ServiceClient(spawn(spec.command, spec.args, { ...spec.options, stdio: ['pipe', 'pipe', 'pipe'] }));
}

async function smoke() {
  const timer = setTimeout(() => {
    console.error(`smoke: no reply from the editor service within ${SMOKE_TIMEOUT_MS / 1000} s`);
    app.exit(1);
  }, SMOKE_TIMEOUT_MS);
  try {
    const missing = missingResources(resourcesDir);
    if (missing.length) throw new Error(`missing from the app: ${missing.join(', ')}`);
    const service = startService();
    const hello = await service.call('hello', {});
    console.log(JSON.stringify(hello));
    await engineLoads(service);
    console.log('smoke: engine ok');
    console.log(`smoke: bridge hello ${JSON.stringify(await bridgeHello(service))}`);
    await service.close();
    clearTimeout(timer);
    app.exit(0);
  } catch (err) {
    console.error(`smoke: ${err.message}`);
    app.exit(1);
  }
}

// Asks the service to open a temp file that is not a save (see checkEngineLoads); the file is gone before smoke exits.
async function engineLoads(service) {
  const dir = mkdtempSync(path.join(tmpdir(), 'save-lab-smoke-'));
  try {
    const notASave = path.join(dir, 'not-a-save.txt');
    writeFileSync(notASave, SMOKE_NOT_A_SAVE);
    await checkEngineLoads((method, params) => service.call(method, params), notASave);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

// The real editor window and page, hidden: proves the bundled page is allowed through the bridge on this platform.
async function bridgeHello(service) {
  const window = createEditorWindow({ show: false });
  registerBridge(service, window);
  await window.loadURL(editorPageUrl(uiDir));
  const reply = await window.webContents.executeJavaScript(BRIDGE_HELLO);
  if (!reply?.ok) throw new Error(`the editor page could not use the bridge (${reply?.key}): ${reply?.message}`);
  return reply.result;
}

// Every handler answers only the bundled editor page and replies {ok, result} | {ok: false, error} (see preload.cjs).
// Show in folder reveals only the file the last successful save wrote, as the service reported it.
function registerBridge(service, window) {
  let lastSaved = null;
  ipcMain.handle('saveLab:call', bridgeHandler(uiDir, rememberSaved(serviceCaller(service), (output) => {
    lastSaved = output;
  })));
  ipcMain.handle('saveLab:showInFolder', bridgeHandler(uiDir, async (requested) => {
    shell.showItemInFolder(showInFolderTarget(requested, lastSaved));
    return null;
  }));
  ipcMain.handle('saveLab:chooseFile', bridgeHandler(uiDir, async () => {
    const { canceled, filePaths } = await dialog.showOpenDialog(window, { properties: ['openFile', 'dontAddToRecent'] });
    return canceled || filePaths.length === 0 ? null : filePaths[0];
  }));
  // macOS and Windows dialogs ask "Replace?" for an existing file; Save Lab never replaces one, so such a pick is
  // refused here with output_exists and the UI asks for a new name. Nothing is written either way. The suggestion
  // itself moves to a free name (story-edited-2.jsav) so a second save of the same file doesn't start on that refusal.
  ipcMain.handle('saveLab:chooseOutput', bridgeHandler(uiDir, async (suggested) => chosenOutput(
    await dialog.showSaveDialog(window, {
      defaultPath: freeOutputPath(suggested),
      properties: ['createDirectory', 'dontAddToRecent'],
    }))));
}

// Quitting waits for the service to stop (up to its grace period) so a save in progress finishes.
function closeServiceOnQuit(service) {
  let stopped = !service;
  app.on('before-quit', (event) => {
    if (stopped) return;
    event.preventDefault();
    stopped = true;
    service.close().finally(() => app.quit());
  });
}

function lockDown(window) {
  session.defaultSession.setPermissionRequestHandler((_wc, _permission, callback) => callback(false));
  window.webContents.on('will-navigate', (event, url) => {
    if (!isAllowedNavigation(url, uiDir)) event.preventDefault();
  });
  window.webContents.on('will-redirect', (event, url) => {
    if (!isAllowedNavigation(url, uiDir)) event.preventDefault();
  });
  // Links such as the Save Garage credit open in the user's browser, never inside the app, and only the allowlisted
  // pages (shell-core EXTERNAL_LINKS).
  window.webContents.setWindowOpenHandler(({ url }) => {
    if (isAllowedExternal(url)) shell.openExternal(url);
    return { action: 'deny' };
  });
}

function createEditorWindow(options = {}) {
  const window = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 900,
    minHeight: 640,
    title: 'GTA VI Save Lab',
    webPreferences: WEB_PREFERENCES(path.join(HERE, 'preload.cjs')),
    ...options,
  });
  lockDown(window);
  return window;
}

async function openEditor() {
  let service = null;
  let startupError = null;
  try {
    service = startService();
  } catch (err) {
    startupError = err;
  }
  const window = createEditorWindow();
  registerBridge(service, window);
  closeServiceOnQuit(service);
  if (startupError) dialog.showErrorBox('GTA VI Save Lab', startupError.message);
  if (!existsSync(editorPage)) {
    dialog.showErrorBox('GTA VI Save Lab', `The editor interface is missing (${editorPage}).`);
    app.exit(1);
    return;
  }
  try {
    await window.loadURL(editorPageUrl(uiDir));
  } catch (err) {
    dialog.showErrorBox('GTA VI Save Lab', `The editor interface could not be loaded: ${err.message}`);
  }
}

if (SMOKE) {
  app.whenReady().then(smoke);
} else {
  app.whenReady().then(openEditor);
  app.on('window-all-closed', () => app.quit());
}
