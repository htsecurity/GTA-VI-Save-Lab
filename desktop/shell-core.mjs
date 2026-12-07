// Electron-free parts of the desktop shell: where the bundled Python lives, how the editor service is spawned,
// and the JSON-lines client that relays window.saveLab.call. Kept apart from main.mjs so node --test can load it.
import { existsSync } from 'node:fs';
import path from 'node:path';
import { StringDecoder } from 'node:string_decoder';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const BOOTSTRAP = "import sys, runpy; sys.path.insert(0, sys.argv[1]); runpy.run_module('savelab.service', run_name='__main__', alter_sys=True)";
export const ENGINE_ENV = 'SAVE_LAB_ENGINE';
const STDERR_TAIL_BYTES = 4096;
/** How long close() lets the service finish (a save in progress, its temp file cleaned) before killing it. */
export const CLOSE_GRACE_MS = 3000;
/** How many numbered names (-2, -3, ...) the save dialog's suggestion tries before it gives up on finding a free one. */
const FREE_NAME_TRIES = 1000;

const pathFor = (platform) => (platform === 'win32' ? path.win32 : path.posix);

/** Interpreter inside an extracted python-build-standalone install_only tree. */
export function pythonExecutable(pythonHome, platform) {
  const p = pathFor(platform);
  return platform === 'win32' ? p.join(pythonHome, 'python.exe') : p.join(pythonHome, 'bin', 'python3');
}

/** Bundled interpreter of a packaged app: electron-builder copies build/python/<target> to resources/python. */
export function pythonPath(resourcesDir, platform) {
  return pythonExecutable(pathFor(platform).join(resourcesDir, 'python'), platform);
}

/** fetch-python target for this machine, or null when no runtime is published for it. */
export function runtimeTarget(platform, arch) {
  const os = { darwin: 'mac', win32: 'win', linux: 'linux' }[platform];
  const target = os && `${os}-${arch}`;
  return ['mac-arm64', 'mac-x64', 'win-x64', 'linux-x64'].includes(target) ? target : null;
}

/**
 * Exact command for the editor service: never a shell, never a PATH lookup. -B because the installed app is read-only
 * (Program Files, AppImage) or sealed by its signature (a .pyc under Contents/Resources breaks codesign --verify), and
 * -I ignores PYTHONDONTWRITEBYTECODE. -X utf8 makes file names and text UTF-8 whatever the system locale or code page.
 */
export function serviceSpawnSpec({ resourcesDir, python, platform, env }) {
  return {
    command: python,
    args: ['-I', '-B', '-X', 'utf8', '-c', BOOTSTRAP, resourcesDir],
    options: {
      cwd: resourcesDir,
      env: { ...env, [ENGINE_ENV]: pathFor(platform).join(resourcesDir, 'vendor', 'save-garage') },
      shell: false,
      windowsHide: true,
    },
  };
}

/** One JSON-RPC request line. Non-ASCII is escaped so the pipe carries only ASCII whatever the child's encoding. */
export function encodeRequest(id, method, params) {
  const json = JSON.stringify({ jsonrpc: '2.0', id, method, params });
  return `${json.replace(/[\u0080-\uffff]/g, (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`)}\n`;
}

export class ServiceError extends Error {
  constructor(message, key, code, values = {}) {
    super(message);
    this.name = 'SaveLabError';
    this.key = key;
    this.code = code;
    this.values = values;
  }
}

/** Errors cross the context bridge as plain objects: custom properties on Error instances are dropped there. */
export function toBridgeError(err) {
  const key = typeof err?.key === 'string' ? err.key : 'unexpected';
  const values = err?.values && typeof err.values === 'object' && !Array.isArray(err.values) ? { ...err.values } : {};
  return {
    name: 'SaveLabError',
    message: String(err?.message ?? err),
    key,
    code: typeof err?.code === 'number' ? err.code : null,
    // The UI reads error.data.key / error.data.values, the same shape as the service's JSON-RPC error.
    data: { key, values },
  };
}

/**
 * The saveLab:call relay. A service that never started is service_unavailable (the UI asks the user to restart or
 * reinstall Save Lab), never a file error.
 */
export function serviceCaller(service) {
  return async (method, params) => {
    if (!service) throw new ServiceError('The editor service is not running.', 'service_unavailable', null);
    return service.call(String(method), params ?? {});
  };
}

/**
 * The only pages the app opens in the user's browser: Save Lab's repo, Save Garage's repo, GarlicTransfer's repo (each
 * with its sub-paths) and Save Garage's support page (that page only).
 */
export const EXTERNAL_LINKS = Object.freeze([
  { host: 'github.com', path: '/htsecurity/GTA-VI-Save-Lab', subPaths: true },
  { host: 'github.com', path: '/NotHGM/save-garage', subPaths: true },
  { host: 'github.com', path: '/earthonion/GarlicTransfer', subPaths: true },
  { host: 'savegarage.dev', path: '/support', subPaths: false },
]);

/**
 * True only for an https URL on an allowlisted host with no user, password or port, whose path is an allowlisted one
 * or, where sub-paths are allowed, starts with it followed by '/'. github.com.evil.com, GTA-VI-Save-Lab-evil, http:,
 * javascript: and file: are all refused.
 */
export function isAllowedExternal(url) {
  if (typeof url !== 'string') return false;
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return false;
  }
  if (parsed.protocol !== 'https:' || parsed.username || parsed.password || parsed.port) return false;
  return EXTERNAL_LINKS.some(({ host, path: prefix, subPaths }) => parsed.hostname === host
    && (parsed.pathname === prefix || (subPaths && parsed.pathname.startsWith(`${prefix}/`))));
}

/**
 * The path Show in folder may reveal: only the file the last successful save wrote (lastSaved), compared exactly.
 * Anything else is refused with show_in_folder_refused.
 */
export function showInFolderTarget(requested, lastSaved) {
  if (typeof requested !== 'string' || !requested || typeof lastSaved !== 'string' || requested !== lastSaved) {
    throw new ServiceError('Only the file Save Lab just saved can be shown in its folder.', 'show_in_folder_refused',
      null);
  }
  return lastSaved;
}

/**
 * Wraps the saveLab:call relay: after a successful save, onSaved gets the output path the service reports writing.
 * A failed save leaves the last one in place.
 */
export function rememberSaved(caller, onSaved) {
  return async (method, params) => {
    const result = await caller(method, params);
    if (String(method) === 'save' && typeof result?.output === 'string' && result.output) onSaved(result.output);
    return result;
  };
}

/** Relays calls to the service over stdio, one JSON object per line, replies matched by id. */
export class ServiceClient {
  #child;
  #nextId = 1;
  #pending = new Map();
  #buffer = '';
  #decoder = new StringDecoder('utf8');
  #stderr = '';
  #exited = null;
  #closed = false;
  #closing = null;

  constructor(child) {
    this.#child = child;
    child.stdout.on('data', (chunk) => this.#onData(chunk));
    child.stderr?.on('data', (chunk) => {
      this.#stderr = (this.#stderr + chunk.toString('utf8')).slice(-STDERR_TAIL_BYTES);
    });
    child.stdin.on('error', () => {}); // a dead child surfaces through 'close' below
    child.on('error', (err) => {
      this.#closed = true;
      this.#fail(`Could not start the editor service: ${err.message}`);
    });
    // 'close' comes after the child's stdout and stderr are drained, so a last reply and the stderr tail aren't lost.
    child.on('close', (code, signal) => {
      this.#closed = true;
      this.#fail(`The editor service stopped (${signal ?? `exit code ${code}`}).`);
    });
  }

  get stderr() {
    return this.#stderr;
  }

  call(method, params) {
    if (this.#exited) return Promise.reject(new ServiceError(this.#exited, 'service_exited', null));
    const id = this.#nextId++;
    return new Promise((resolve, reject) => {
      this.#pending.set(id, { resolve, reject });
      this.#child.stdin.write(encodeRequest(id, method, params ?? {}));
    });
  }

  /**
   * Ends the service's stdin so it finishes the request in hand and exits; kills it if it is still running after
   * graceMs. Resolves once it has stopped (or been killed).
   */
  close({ graceMs = CLOSE_GRACE_MS } = {}) {
    if (!this.#closing) {
      this.#closing = new Promise((resolve) => {
        if (this.#closed) {
          resolve();
          return;
        }
        const timer = setTimeout(() => {
          this.#child.kill();
          resolve();
        }, graceMs);
        this.#child.once('close', () => {
          clearTimeout(timer);
          resolve();
        });
        this.#child.once('error', () => {
          clearTimeout(timer);
          resolve();
        });
        this.#child.stdin.end();
      });
    }
    return this.#closing;
  }

  #onData(chunk) {
    this.#buffer += this.#decoder.write(chunk);
    let newline;
    while ((newline = this.#buffer.indexOf('\n')) >= 0) {
      const line = this.#buffer.slice(0, newline).trim();
      this.#buffer = this.#buffer.slice(newline + 1);
      if (line) this.#onLine(line);
    }
  }

  #onLine(line) {
    let reply;
    try {
      reply = JSON.parse(line);
    } catch {
      this.#stderr = `${this.#stderr}\n[stdout] ${line}`.slice(-STDERR_TAIL_BYTES);
      return;
    }
    const waiter = this.#pending.get(reply?.id);
    if (!waiter) return;
    this.#pending.delete(reply.id);
    if (reply.error) {
      const { message, code, data } = reply.error;
      waiter.reject(new ServiceError(String(message), typeof data?.key === 'string' ? data.key : 'service_error', code,
        data?.values));
    } else {
      waiter.resolve(reply.result);
    }
  }

  #fail(reason) {
    if (this.#exited) return;
    const detail = this.#stderr.trim();
    this.#exited = detail ? `${reason}\n${detail}` : reason;
    for (const { reject } of this.#pending.values()) reject(new ServiceError(this.#exited, 'service_exited', null));
    this.#pending.clear();
  }
}

export const WEB_PREFERENCES = (preload) => ({
  preload,
  contextIsolation: true,
  nodeIntegration: false,
  sandbox: true,
  webSecurity: true,
  allowRunningInsecureContent: false,
  spellcheck: false,
});

/** What --smoke expects in the resources folder: the editor page and Save Garage's section-7 NOTICE. */
export const REQUIRED_RESOURCES = ['ui/index.html', 'vendor/save-garage/NOTICE'];

/** Required resources missing from resourcesDir, as full paths (empty when all are there). */
export function missingResources(resourcesDir, exists = existsSync) {
  return REQUIRED_RESOURCES.map((relative) => path.join(resourcesDir, ...relative.split('/')))
    .filter((file) => !exists(file));
}

/** What --smoke writes to the file it asks the service to open: plain text, so it is never a JSAV save. */
export const SMOKE_NOT_A_SAVE = 'GTA VI Save Lab smoke test: this file is not a save.\n';

/**
 * The --smoke engine check: open on a file that is not a save. The service loads and hash-checks the engine before it
 * reads the file, so only a refusal with jsav_required proves the engine loaded. Throws on anything else.
 */
export async function checkEngineLoads(call, notASavePath) {
  try {
    await call('open', { path: notASavePath });
  } catch (err) {
    if (err?.key === 'jsav_required') return;
    throw new Error(`opening a file that is not a save gave ${err?.key ?? 'no key'}, not jsav_required: ${err?.message}`);
  }
  throw new Error('the editor service opened a file that is not a save');
}

/**
 * The save dialog's answer: the chosen path, or null when cancelled. A path that already exists is refused with
 * output_exists (the UI asks for a new name), because the service never overwrites a file whatever the dialog promised.
 */
export function chosenOutput({ canceled, filePath }, exists = existsSync) {
  if (canceled || !filePath) return null;
  if (exists(filePath)) {
    throw new ServiceError('The output path already exists. Choose a new file.', 'output_exists', null);
  }
  return filePath;
}

/**
 * The save dialog's suggested path, or the first free numbered one (story-edited-2.jsav, -3, ...) when it already
 * exists, so a second save of the same file isn't offered a name Save Lab will refuse. Only the file name changes; the
 * folder part comes back byte for byte. undefined when there is no suggestion.
 */
export function freeOutputPath(suggested, exists = existsSync, platform = process.platform) {
  if (typeof suggested !== 'string' || !suggested) return undefined;
  if (!exists(suggested)) return suggested;
  const extension = pathFor(platform).extname(suggested);
  const stem = suggested.slice(0, suggested.length - extension.length);
  for (let n = 2; n <= FREE_NAME_TRIES; n += 1) {
    const candidate = `${stem}-${n}${extension}`;
    if (!exists(candidate)) return candidate;
  }
  return suggested;
}

/**
 * The editor page's file: URL. Built with pathToFileURL because Electron's loadFile leaves a '%' in the install path
 * unescaped: the page then fails the sender guard below ('100% done') or doesn't load at all ('a%41b').
 */
export function editorPageUrl(uiDir, platform = process.platform) {
  return pathToFileURL(pathFor(platform).join(uiDir, 'index.html'), { windows: platform === 'win32' }).href;
}

/**
 * Wraps an ipcMain.handle handler: only the bundled editor page may call it, and the reply is an envelope
 * {ok, result} | {ok: false, error} because Electron strips custom properties from errors thrown across IPC.
 */
export function bridgeHandler(uiDir, handler, platform = process.platform) {
  return async (event, ...args) => {
    try {
      if (!isAllowedNavigation(event?.senderFrame?.url ?? '', uiDir, platform)) {
        throw new ServiceError('Only the GTA VI Save Lab editor page can use the bridge.', 'untrusted_sender', null);
      }
      return { ok: true, result: await handler(...args) };
    } catch (err) {
      return { ok: false, error: toBridgeError(err) };
    }
  };
}

/**
 * Only file: pages inside the bundled ui folder may load in the window. Windows paths compare without case: Chromium
 * writes the drive letter in upper case while resourcesPath keeps the casing the app was launched with.
 */
export function isAllowedNavigation(url, uiDir, platform = process.platform) {
  const p = pathFor(platform);
  const windows = platform === 'win32';
  const fold = (value) => (windows ? value.toLowerCase() : value);
  let target;
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== 'file:') return false;
    target = fold(p.resolve(fileURLToPath(parsed, { windows })));
  } catch {
    return false;
  }
  const root = fold(p.resolve(uiDir));
  return target.startsWith(root + p.sep);
}
